"""FastAPI application composition root."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import database
from .routers import auth, catalog, chat, image_search, orders, payments, seller
from .services.auth import auth_service
from .services.image_search import image_search_service


app = FastAPI(title="LA Fashion Store API", version="0.2.0")
settings.upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(catalog.router)
app.include_router(seller.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(image_search.router)


@app.on_event("startup")
def startup():
    with database.connect():
        pass
    admin_email, admin_password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if admin_email and admin_password:
        with database.connect() as conn:
            conn.execute("UPDATE users SET role='customer' WHERE role='admin' AND email<>? COLLATE NOCASE", (admin_email.strip(),))
            existing = conn.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE", (admin_email.strip(),)).fetchone()
            if not existing:
                conn.execute("INSERT INTO users(email,full_name,password_hash,role) VALUES(?,?,?,'admin')", (admin_email.strip().lower(), "Quản trị viên", auth_service.hash_password(admin_password)))
            admin = conn.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE", (admin_email.strip(),)).fetchone()
            if admin:
                conn.execute("UPDATE products SET seller_id=? WHERE seller_id IS NULL OR seller_id!=?", (admin["id"], admin["id"]))
    image_search_service.load()


@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {"status": "ok", "model_loaded": image_search_service.classifier is not None}


app.mount("/", StaticFiles(directory=settings.root / "web", html=True), name="web")
