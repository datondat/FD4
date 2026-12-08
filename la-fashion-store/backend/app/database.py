"""SQLite access and schema migrations."""
import sqlite3
from pathlib import Path
from typing import Optional

from ai.train import LABELS
from .config import settings


class Database:
    """Owns database connections, schema setup, and reusable catalog queries."""

    def __init__(self, path: Path = settings.db_path):
        self.path = path

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        self._ensure_schema(conn)
        return conn

    @staticmethod
    def _ensure_schema(conn):
        conn.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            category_id INTEGER NOT NULL CHECK(category_id BETWEEN 0 AND 9),
            price REAL NOT NULL CHECK(price >= 0), description TEXT NOT NULL DEFAULT '',
            image_url TEXT NOT NULL DEFAULT '', stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            image_embedding TEXT NOT NULL DEFAULT '')""")
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL, password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('customer','admin')))""")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(products)").fetchall()}
        if "seller_id" not in columns:
            conn.execute("ALTER TABLE products ADD COLUMN seller_id INTEGER")
        if "image_embedding" not in columns:
            conn.execute("ALTER TABLE products ADD COLUMN image_embedding TEXT NOT NULL DEFAULT ''")
        conn.execute("CREATE TABLE IF NOT EXISTS seller_profiles (user_id INTEGER PRIMARY KEY, store_name TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(user_id) REFERENCES users(id))")
        conn.execute("""CREATE TABLE IF NOT EXISTS chat_conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL, seller_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(product_id,buyer_id,seller_id),
            FOREIGN KEY(product_id) REFERENCES products(id),
            FOREIGN KEY(buyer_id) REFERENCES users(id),
            FOREIGN KEY(seller_id) REFERENCES users(id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL, body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(conversation_id) REFERENCES chat_conversations(id),
            FOREIGN KEY(sender_id) REFERENCES users(id))""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_conversation ON chat_messages(conversation_id,id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_participants ON chat_conversations(buyer_id,seller_id,updated_at)")
        conn.execute("""CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5), comment TEXT NOT NULL DEFAULT '',
            seller_reply TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            seller_replied_at TEXT, UNIQUE(product_id,user_id),
            FOREIGN KEY(product_id) REFERENCES products(id), FOREIGN KEY(user_id) REFERENCES users(id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            shipping_address TEXT NOT NULL, phone TEXT NOT NULL,
            total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS order_items (
            order_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price REAL NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id))""")
        order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}
        for name, definition in (
            ("payment_status", "TEXT NOT NULL DEFAULT 'unpaid'"),
            ("payment_method", "TEXT NOT NULL DEFAULT 'sepay'"),
            ("payment_invoice", "TEXT"),
            ("payment_reference", "TEXT"),
            ("paid_at", "TEXT"),
        ):
            if name not in order_columns:
                conn.execute(f"ALTER TABLE orders ADD COLUMN {name} {definition}")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_payment_invoice ON orders(payment_invoice)")
        conn.execute("""CREATE TABLE IF NOT EXISTS payment_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, provider TEXT NOT NULL,
            provider_event_id TEXT NOT NULL UNIQUE, order_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(order_id) REFERENCES orders(id))""")

    @staticmethod
    def serialize_product(row, include_embedding=False):
        item = dict(row)
        item["category"] = LABELS[item["category_id"]]
        if not include_embedding:
            item.pop("image_embedding", None)
        return item

    def list_products(self, where="", params=(), limit: Optional[int] = None, offset: int = 0, include_embedding=False):
        sql = "SELECT p.*, COALESCE(AVG(r.rating),0) average_rating, COUNT(r.id) review_count FROM products p LEFT JOIN reviews r ON r.product_id=p.id "
        sql += f"{where} GROUP BY p.id ORDER BY p.id DESC"
        values = list(params)
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            values.extend((limit, offset))
        with self.connect() as db:
            rows = db.execute(sql, values).fetchall()
        return [self.serialize_product(row, include_embedding=include_embedding) for row in rows]

    def user_payload(self, user_id: int):
        with self.connect() as db:
            row = db.execute("SELECT id,email,full_name,role FROM users WHERE id=?", (user_id,)).fetchone()
            if not row:
                return None
        return {**dict(row), "is_seller": row["role"] == "admin"}


database = Database()
