"""Authentication and signed session token service."""
import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
import time

import pymysql

from fastapi import Depends, Header, HTTPException

from ..config import settings
from ..database import database


class AuthService:
    def __init__(self, db=database, secret=settings.auth_secret):
        self.db = db
        self.secret = secret

    @staticmethod
    def hash_password(password: str, salt=None):
        salt = salt or secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240_000)
        return base64.urlsafe_b64encode(salt + digest).decode()

    @staticmethod
    def verify_password(password: str, encoded: str):
        raw = base64.urlsafe_b64decode(encoded.encode())
        calculated = hashlib.pbkdf2_hmac("sha256", password.encode(), raw[:16], 240_000)
        return hmac.compare_digest(raw[16:], calculated)

    def create_token(self, user: dict):
        payload = base64.urlsafe_b64encode(json.dumps({"sub": user["id"], "role": user["role"], "exp": int(time.time()) + 86_400}).encode()).decode().rstrip("=")
        signature = base64.urlsafe_b64encode(hmac.new(self.secret, payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        return payload + "." + signature

    def authenticate_token(self, token: str):
        try:
            payload, signature = token.split(".", 1)
            expected = base64.urlsafe_b64encode(hmac.new(self.secret, payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
            if not hmac.compare_digest(signature, expected):
                raise ValueError()
            data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
            if data["exp"] < int(time.time()):
                raise ValueError()
            user = self.db.user_payload(data["sub"])
            if not user:
                raise ValueError()
            return user
        except (ValueError, KeyError, TypeError, json.JSONDecodeError, binascii.Error):
            raise HTTPException(401, "Phiên đăng nhập không hợp lệ hoặc đã hết hạn", headers={"WWW-Authenticate": "Bearer"})

    def register(self, body):
        email = body.email.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or not body.full_name.strip():
            raise HTTPException(422, "Email hoặc họ tên không hợp lệ")
        recovery_code = secrets.token_urlsafe(32)
        try:
            with self.db.connect() as conn:
                cur = conn.execute("INSERT INTO users(email,full_name,password_hash,role,recovery_code_hash) VALUES(%s,%s,%s,'customer',%s)", (email, body.full_name.strip(), self.hash_password(body.password), self.hash_recovery_code(recovery_code)))
                user_id = cur.lastrowid
        except pymysql.err.IntegrityError as exc:
            raise HTTPException(409, "Email này đã được đăng ký") from exc
        user = self.db.user_payload(user_id)
        return {"access_token": self.create_token(user), "token_type": "bearer", "user": user, "recovery_code": recovery_code}

    @staticmethod
    def hash_recovery_code(code: str) -> str:
        return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()

    def create_recovery_code(self, user: dict):
        code = secrets.token_urlsafe(32)
        with self.db.connect() as conn:
            conn.execute("UPDATE users SET recovery_code_hash=%s WHERE id=%s", (self.hash_recovery_code(code), user["id"]))
        return {"recovery_code": code}

    def recover_password(self, body):
        email = body.email.strip().lower()
        candidate_hash = self.hash_recovery_code(body.recovery_code)
        with self.db.connect() as conn:
            row = conn.execute("SELECT id,recovery_code_hash FROM users WHERE email=%s", (email,)).fetchone()
            expected_hash = row["recovery_code_hash"] if row and row["recovery_code_hash"] else "0" * 64
            if not hmac.compare_digest(candidate_hash, expected_hash) or not row or not row["recovery_code_hash"]:
                raise HTTPException(400, "Email hoặc mã khôi phục không đúng")
            next_code = secrets.token_urlsafe(32)
            conn.execute("UPDATE users SET password_hash=%s,recovery_code_hash=%s WHERE id=%s", (self.hash_password(body.new_password), self.hash_recovery_code(next_code), row["id"]))
        return {"message": "Đã đổi mật khẩu. Hãy lưu mã khôi phục mới ở nơi an toàn.", "recovery_code": next_code}

    def login(self, body):
        with self.db.connect() as conn:
            row = conn.execute("SELECT id,email,full_name,role,password_hash FROM users WHERE email=%s", (body.email.strip(),)).fetchone()
        if not row or not self.verify_password(body.password, row["password_hash"]):
            raise HTTPException(401, "Email hoặc mật khẩu không đúng")
        user = self.db.user_payload(row["id"])
        return {"access_token": self.create_token(user), "token_type": "bearer", "user": user}


auth_service = AuthService()


def current_user(authorization: str | None = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Vui lòng đăng nhập", headers={"WWW-Authenticate": "Bearer"})
    return auth_service.authenticate_token(authorization[7:])


def seller_or_admin(user: dict = Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Chỉ chủ cửa hàng mới được quản lý sản phẩm và trả lời khách")
    return user
