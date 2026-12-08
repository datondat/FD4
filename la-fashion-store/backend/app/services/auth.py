"""Authentication and signed session token service."""
import base64
import binascii
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time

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
        try:
            with self.db.connect() as conn:
                cur = conn.execute("INSERT INTO users(email,full_name,password_hash,role) VALUES(?,?,?,'customer')", (email, body.full_name.strip(), self.hash_password(body.password)))
                if body.account_type == "seller":
                    store_name = (body.store_name or "").strip() or body.full_name.strip()
                    conn.execute("INSERT INTO seller_profiles(user_id,store_name) VALUES(?,?)", (cur.lastrowid, store_name))
                user_id = cur.lastrowid
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Email này đã được đăng ký") from exc
        user = self.db.user_payload(user_id)
        return {"access_token": self.create_token(user), "token_type": "bearer", "user": user}

    def login(self, body):
        with self.db.connect() as conn:
            row = conn.execute("SELECT id,email,full_name,role,password_hash FROM users WHERE email=? COLLATE NOCASE", (body.email.strip(),)).fetchone()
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
    if user["role"] != "admin" and not user.get("is_seller"):
        raise HTTPException(403, "Hãy đăng ký tài khoản người bán để thao tác")
    return user
