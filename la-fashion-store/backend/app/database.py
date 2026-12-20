"""MySQL/MariaDB access and schema setup (XAMPP compatible)."""
from typing import Optional

import pymysql
from pymysql.cursors import DictCursor

from ai.train import LABELS
from .config import settings


class DatabaseConnection:
    """Small DB-API adapter preserving the project's conn.execute() interface."""

    def __init__(self, raw_connection):
        self.raw = raw_connection

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type:
                self.raw.rollback()
            else:
                self.raw.commit()
        finally:
            self.raw.close()

    def execute(self, sql, params=()):
        cursor = self.raw.cursor()
        cursor.execute(sql, params)
        return cursor


class Database:
    """Owns MySQL connections, schema setup, and reusable catalog queries."""

    def __init__(self):
        self._initialized = False

    def connect(self):
        raw = pymysql.connect(
            host=settings.db_host,
            port=settings.db_port,
            user=settings.db_user,
            password=settings.db_password,
            database=settings.db_name,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
            connect_timeout=8,
        )
        return DatabaseConnection(raw)

    def initialize(self):
        """Create the application schema and add columns to older databases."""
        if self._initialized:
            return
        statements = [
            """CREATE TABLE IF NOT EXISTS products (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                category_id INT NOT NULL,
                price DOUBLE NOT NULL,
                description VARCHAR(2000) NOT NULL DEFAULT '',
                image_url VARCHAR(2048) NOT NULL DEFAULT '',
                stock INT NOT NULL DEFAULT 0,
                seller_id BIGINT UNSIGNED NULL,
                image_embedding MEDIUMTEXT NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS users (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(190) NOT NULL UNIQUE,
                full_name VARCHAR(255) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL,
                recovery_code_hash CHAR(64) NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS seller_profiles (
                user_id BIGINT UNSIGNED NOT NULL PRIMARY KEY,
                store_name VARCHAR(255) NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_seller_profile_user FOREIGN KEY (user_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS chat_conversations (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                product_id BIGINT UNSIGNED NOT NULL,
                buyer_id BIGINT UNSIGNED NOT NULL,
                seller_id BIGINT UNSIGNED NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE KEY uq_chat_participants (product_id,buyer_id,seller_id),
                CONSTRAINT fk_chat_product FOREIGN KEY (product_id) REFERENCES products(id),
                CONSTRAINT fk_chat_buyer FOREIGN KEY (buyer_id) REFERENCES users(id),
                CONSTRAINT fk_chat_seller FOREIGN KEY (seller_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS chat_messages (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                conversation_id BIGINT UNSIGNED NOT NULL,
                sender_id BIGINT UNSIGNED NOT NULL,
                body VARCHAR(2000) NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_message_conversation FOREIGN KEY (conversation_id) REFERENCES chat_conversations(id),
                CONSTRAINT fk_message_sender FOREIGN KEY (sender_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS reviews (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                product_id BIGINT UNSIGNED NOT NULL,
                user_id BIGINT UNSIGNED NOT NULL,
                rating INT NOT NULL,
                comment VARCHAR(2000) NOT NULL DEFAULT '',
                seller_reply VARCHAR(2000) NOT NULL DEFAULT '',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                seller_replied_at DATETIME NULL,
                UNIQUE KEY uq_review_product_user (product_id,user_id),
                CONSTRAINT fk_review_product FOREIGN KEY (product_id) REFERENCES products(id),
                CONSTRAINT fk_review_user FOREIGN KEY (user_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS orders (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                user_id BIGINT UNSIGNED NOT NULL,
                shipping_address VARCHAR(1000) NOT NULL,
                phone VARCHAR(50) NOT NULL,
                total DOUBLE NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'pending',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                payment_status VARCHAR(30) NOT NULL DEFAULT 'unpaid',
                payment_method VARCHAR(30) NOT NULL DEFAULT 'sepay',
                payment_invoice VARCHAR(190) NULL,
                payment_reference VARCHAR(190) NULL,
                paid_at DATETIME NULL,
                CONSTRAINT fk_order_user FOREIGN KEY (user_id) REFERENCES users(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS order_items (
                order_id BIGINT UNSIGNED NOT NULL,
                product_id BIGINT UNSIGNED NOT NULL,
                product_name VARCHAR(255) NOT NULL,
                quantity INT NOT NULL,
                unit_price DOUBLE NOT NULL,
                CONSTRAINT fk_order_item_order FOREIGN KEY (order_id) REFERENCES orders(id),
                CONSTRAINT fk_order_item_product FOREIGN KEY (product_id) REFERENCES products(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS payment_events (
                id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                provider VARCHAR(40) NOT NULL,
                provider_event_id VARCHAR(190) NOT NULL UNIQUE,
                order_id BIGINT UNSIGNED NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_payment_order FOREIGN KEY (order_id) REFERENCES orders(id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
        ]
        with self.connect() as conn:
            for statement in statements:
                conn.execute(statement)
            self._ensure_column(conn, "products", "seller_id", "BIGINT UNSIGNED NULL")
            self._ensure_column(conn, "products", "image_embedding", "MEDIUMTEXT NULL")
            self._ensure_column(conn, "users", "recovery_code_hash", "CHAR(64) NULL")
            for name, definition in (
                ("payment_status", "VARCHAR(30) NOT NULL DEFAULT 'unpaid'"),
                ("payment_method", "VARCHAR(30) NOT NULL DEFAULT 'sepay'"),
                ("payment_invoice", "VARCHAR(190) NULL"),
                ("payment_reference", "VARCHAR(190) NULL"),
                ("paid_at", "DATETIME NULL"),
            ):
                self._ensure_column(conn, "orders", name, definition)
            self._ensure_index(conn, "chat_messages", "idx_chat_messages_conversation", "conversation_id,id")
            self._ensure_index(conn, "chat_conversations", "idx_chat_participants", "buyer_id,seller_id,updated_at")
            self._ensure_index(conn, "orders", "idx_orders_payment_invoice", "payment_invoice", unique=True)
            self._ensure_index(conn, "orders", "idx_orders_payment_expiry", "payment_status,created_at")
        self._initialized = True

    @staticmethod
    def _ensure_column(conn, table, name, definition):
        columns = conn.execute(f"SHOW COLUMNS FROM `{table}`").fetchall()
        if name not in {row["Field"] for row in columns}:
            conn.execute(f"ALTER TABLE `{table}` ADD COLUMN `{name}` {definition}")

    @staticmethod
    def _ensure_index(conn, table, name, columns, unique=False):
        exists = conn.execute(
            "SELECT 1 FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name=%s AND index_name=%s LIMIT 1",
            (table, name),
        ).fetchone()
        if not exists:
            qualifier = "UNIQUE " if unique else ""
            conn.execute(f"CREATE {qualifier}INDEX `{name}` ON `{table}` ({columns})")

    @staticmethod
    def serialize_product(row, include_embedding=False):
        item = dict(row)
        item["category"] = LABELS[item["category_id"]]
        if not include_embedding:
            item.pop("image_embedding", None)
        return item

    def list_products(self, where="", params=(), limit: Optional[int] = None, offset: int = 0, include_embedding=False):
        sql = "SELECT p.*, COALESCE((SELECT AVG(r.rating) FROM reviews r WHERE r.product_id=p.id),0) average_rating, "
        sql += "(SELECT COUNT(*) FROM reviews r WHERE r.product_id=p.id) review_count FROM products p "
        sql += f"{where} ORDER BY p.id DESC"
        values = list(params)
        if limit is not None:
            sql += " LIMIT %s OFFSET %s"
            values.extend((limit, offset))
        with self.connect() as db:
            rows = db.execute(sql, values).fetchall()
        return [self.serialize_product(row, include_embedding=include_embedding) for row in rows]

    def user_payload(self, user_id: int):
        with self.connect() as db:
            row = db.execute("SELECT id,email,full_name,role FROM users WHERE id=%s", (user_id,)).fetchone()
            if not row:
                return None
        return {**dict(row), "is_seller": row["role"] == "admin"}


database = Database()
