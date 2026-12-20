"""FastAPI application composition root."""
import asyncio
import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import database
from .routers import auth, catalog, chat, image_search, orders, payments, seller
from .services.auth import auth_service
from .services.image_search import image_search_service
from .services.store import store_service


app = FastAPI(title="LA Fashion Store API", version="0.2.0")
logger = logging.getLogger(__name__)
_order_expiry_task = None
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


async def _expire_unpaid_orders_periodically():
    while True:
        try:
            removed = await asyncio.to_thread(store_service.delete_expired_unpaid_orders)
            if removed:
                logger.info("Deleted %s unpaid orders older than 30 minutes", removed)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Could not delete expired unpaid orders")
        await asyncio.sleep(15)


@app.on_event("startup")
async def startup():
    global _order_expiry_task
    database.initialize()
    admin_email, admin_password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if admin_email and admin_password:
        with database.connect() as conn:
            conn.execute("UPDATE users SET role='customer' WHERE role='admin' AND email<>%s", (admin_email.strip(),))
            existing = conn.execute("SELECT id FROM users WHERE email=%s", (admin_email.strip(),)).fetchone()
            if not existing:
                conn.execute("INSERT INTO users(email,full_name,password_hash,role) VALUES(%s,%s,%s,'admin')", (admin_email.strip().lower(), "Quản trị viên", auth_service.hash_password(admin_password)))
            else:
                conn.execute("UPDATE users SET role='admin' WHERE id=%s", (existing["id"],))
            admin = conn.execute("SELECT id FROM users WHERE email=%s", (admin_email.strip(),)).fetchone()
            if admin:
                conn.execute("UPDATE products SET seller_id=%s WHERE seller_id IS NULL OR seller_id!=%s", (admin["id"], admin["id"]))
    image_search_service.load()
    _order_expiry_task = asyncio.create_task(_expire_unpaid_orders_periodically())


@app.on_event("shutdown")
async def shutdown():
    if _order_expiry_task is not None:
        _order_expiry_task.cancel()
        try:
            await _order_expiry_task
        except asyncio.CancelledError:
            pass


@app.get("/api/health", tags=["Hệ thống"])
def health():
    return {"status": "ok", "model_loaded": image_search_service.classifier is not None}


app.mount("/", StaticFiles(directory=settings.root / "web", html=True), name="web")
