"""Catalog, order, review, and image services."""
import io
import json
import uuid
from types import SimpleNamespace
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

from ..config import settings
from ..database import database
from ai.train import LABELS


class StoreService:
    def __init__(self, db=database):
        self.db = db

    def delete_expired_unpaid_orders(self, batch_size=100):
        """Delete unpaid orders older than 30 minutes and release their stock."""
        deleted = 0
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT id FROM orders WHERE payment_status='unpaid' "
                "AND created_at <= NOW() - INTERVAL 30 MINUTE "
                "ORDER BY id LIMIT %s FOR UPDATE",
                (batch_size,),
            ).fetchall()
            for order in rows:
                order_id = order["id"]
                lines = conn.execute(
                    "SELECT product_id,quantity FROM order_items WHERE order_id=%s",
                    (order_id,),
                ).fetchall()
                for line in lines:
                    conn.execute(
                        "UPDATE products SET stock=stock+%s WHERE id=%s",
                        (line["quantity"], line["product_id"]),
                    )
                conn.execute("DELETE FROM payment_events WHERE order_id=%s", (order_id,))
                conn.execute("DELETE FROM order_items WHERE order_id=%s", (order_id,))
                conn.execute("DELETE FROM orders WHERE id=%s", (order_id,))
                deleted += 1
        return deleted

    def products(self, category_id=None, q=None, limit=100, offset=0):
        if category_id is not None and category_id not in LABELS:
            raise HTTPException(400, "category_id phải nằm trong khoảng 0–9")
        clauses, params = [], []
        if category_id is not None:
            clauses.append("p.category_id=%s"); params.append(category_id)
        if q:
            clauses.append("(p.name LIKE %s OR p.description LIKE %s)"); params.extend((f"%{q}%", f"%{q}%"))
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        return self.db.list_products(where, params, min(max(limit, 1), 200), max(offset, 0))

    def create_product(self, item, user, image_url=None, embedding=None):
        url = image_url if image_url is not None else item.image_url
        owner = user["id"] if user.get("is_seller") or user["role"] == "admin" else None
        with self.db.connect() as conn:
            cur = conn.execute("INSERT INTO products(name,category_id,price,description,image_url,stock,seller_id,image_embedding) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", (item.name, item.category_id, item.price, item.description, url, item.stock, owner, json.dumps(embedding) if embedding is not None else ""))
            row = conn.execute("SELECT * FROM products WHERE id=%s", (cur.lastrowid,)).fetchone()
        return self.db.serialize_product(row)

    def update_product(self, product_id, item, user):
        with self.db.connect() as conn:
            owner = conn.execute("SELECT seller_id FROM products WHERE id=%s", (product_id,)).fetchone()
            if not owner:
                raise HTTPException(404, "Không tìm thấy sản phẩm")
            if user["role"] != "admin" and owner["seller_id"] != user["id"]:
                raise HTTPException(403, "Bạn chỉ có thể sửa sản phẩm của cửa hàng mình")
            conn.execute("UPDATE products SET name=%s,category_id=%s,price=%s,description=%s,image_url=%s,stock=%s,image_embedding='' WHERE id=%s", (item.name, item.category_id, item.price, item.description, item.image_url, item.stock, product_id))
            row = conn.execute("SELECT * FROM products WHERE id=%s", (product_id,)).fetchone()
        return self.db.serialize_product(row)

    def delete_product(self, product_id, user):
        with self.db.connect() as conn:
            owner = conn.execute("SELECT seller_id FROM products WHERE id=%s", (product_id,)).fetchone()
            if not owner:
                raise HTTPException(404, "Không tìm thấy sản phẩm")
            if user["role"] != "admin" and owner["seller_id"] != user["id"]:
                raise HTTPException(403, "Bạn chỉ có thể xóa sản phẩm của cửa hàng mình")
            conn.execute("DELETE FROM products WHERE id=%s", (product_id,))

    def seller_products(self, user):
        where, params = ("", ()) if user["role"] == "admin" else ("WHERE p.seller_id=%s", (user["id"],))
        return self.db.list_products(where, params)

    async def create_product_with_image(self, form, image, user):
        if not form.name.strip() or form.category_id not in LABELS or form.price < 0 or form.stock < 0 or len(form.description) > 2000:
            raise HTTPException(422, "Thông tin sản phẩm không hợp lệ")
        raw = await image.read(settings.max_image_bytes + 1)
        if len(raw) > settings.max_image_bytes:
            raise HTTPException(413, "Ảnh vượt quá giới hạn 8 MB")
        try:
            picture = Image.open(io.BytesIO(raw)); picture.verify()
            picture = Image.open(io.BytesIO(raw)).convert("RGB")
        except (UnidentifiedImageError, OSError):
            raise HTTPException(400, "File tải lên không phải ảnh hợp lệ")
        picture.thumbnail((1600, 1600))
        filename = f"{uuid.uuid4().hex}.jpg"
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        picture.save(settings.upload_dir / filename, format="JPEG", quality=90, optimize=True)
        from .image_search import image_search_service
        embedding = image_search_service.classifier.embed(picture) if image_search_service.classifier else None
        product = SimpleNamespace(name=form.name.strip(), category_id=form.category_id, price=form.price, stock=form.stock, description=form.description.strip())
        return self.create_product(product, user, image_url=f"/uploads/{filename}", embedding=embedding)

    async def replace_product_image(self, product_id, image, user):
        with self.db.connect() as conn:
            product = conn.execute("SELECT seller_id FROM products WHERE id=%s", (product_id,)).fetchone()
        if not product:
            raise HTTPException(404, "Không tìm thấy sản phẩm")
        if user["role"] != "admin" and product["seller_id"] != user["id"]:
            raise HTTPException(403, "Bạn chỉ có thể thay ảnh sản phẩm của cửa hàng mình")
        raw = await image.read(settings.max_image_bytes + 1)
        if len(raw) > settings.max_image_bytes:
            raise HTTPException(413, "Ảnh vượt quá giới hạn 8 MB")
        try:
            picture = Image.open(io.BytesIO(raw)); picture.verify()
            picture = Image.open(io.BytesIO(raw)).convert("RGB")
        except (UnidentifiedImageError, OSError):
            raise HTTPException(400, "File tải lên không phải ảnh hợp lệ")
        picture.thumbnail((1600, 1600))
        filename = f"{uuid.uuid4().hex}.jpg"
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        picture.save(settings.upload_dir / filename, format="JPEG", quality=90, optimize=True)
        from .image_search import image_search_service
        embedding = image_search_service.classifier.embed(picture) if image_search_service.classifier else None
        with self.db.connect() as conn:
            conn.execute("UPDATE products SET image_url=%s,image_embedding=%s WHERE id=%s", (f"/uploads/{filename}", json.dumps(embedding) if embedding is not None else "", product_id))
            row = conn.execute("SELECT * FROM products WHERE id=%s", (product_id,)).fetchone()
        return self.db.serialize_product(row)

    def find_similar_products(self, top_predictions, query_embedding, encoder=None, limit=200):
        candidates = top_predictions[:3]
        ids = [int(item["label"]) for item in candidates]
        placeholders = ",".join("%s" for _ in ids)
        products = self.db.list_products(f"WHERE p.category_id IN ({placeholders})", ids, limit=limit, include_embedding=True)
        class_confidence = {int(item["label"]): float(item["confidence"]) for item in candidates}
        query_vector = np.asarray(query_embedding, dtype=np.float32)
        query_norm = float(np.linalg.norm(query_vector))
        backfill_budget = 20
        for product in products:
            try:
                raw_embedding = product.get("image_embedding") or ""
                if not raw_embedding and encoder and backfill_budget > 0 and product.get("image_url", "").startswith("/uploads/"):
                    backfill_budget -= 1
                    image_path = settings.upload_dir / Path(product["image_url"]).name
                    try:
                        with Image.open(image_path) as product_image:
                            raw_embedding = json.dumps(encoder(product_image))
                        with self.db.connect() as conn:
                            conn.execute("UPDATE products SET image_embedding=%s WHERE id=%s AND image_embedding=''", (raw_embedding, product["id"]))
                    except (OSError, UnidentifiedImageError):
                        raw_embedding = ""
                candidate = np.asarray(json.loads(raw_embedding or "[]"), dtype=np.float32)
                candidate_norm = float(np.linalg.norm(candidate))
                score = float(np.dot(query_vector, candidate) / (query_norm * candidate_norm)) if candidate.shape == query_vector.shape and query_norm and candidate_norm else 0.0
            except (ValueError, TypeError):
                score = 0.0
            class_score = class_confidence.get(int(product["category_id"]), 0.0)
            product["similarity"] = max(0.0, min(1.0, 0.85 * score + 0.15 * class_score))
            product.pop("image_embedding", None)
        products.sort(key=lambda row: row["similarity"], reverse=True)
        return products

    def reviews(self, product_id):
        with self.db.connect() as conn:
            if not conn.execute("SELECT 1 FROM products WHERE id=%s", (product_id,)).fetchone():
                raise HTTPException(404, "Không tìm thấy sản phẩm")
            rows = conn.execute("SELECT r.id,r.product_id,r.rating,r.comment,r.seller_reply,r.created_at,r.seller_replied_at,u.full_name FROM reviews r JOIN users u ON u.id=r.user_id WHERE r.product_id=%s ORDER BY r.id DESC", (product_id,)).fetchall()
        return [dict(row) for row in rows]

    def save_review(self, product_id, body, user):
        if user.get("is_seller") or user["role"] == "admin":
            raise HTTPException(403, "Chỉ tài khoản người mua có thể đánh giá")
        with self.db.connect() as conn:
            if not conn.execute("SELECT 1 FROM products WHERE id=%s", (product_id,)).fetchone():
                raise HTTPException(404, "Không tìm thấy sản phẩm")
            conn.execute("INSERT INTO reviews(product_id,user_id,rating,comment) VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE rating=VALUES(rating),comment=VALUES(comment),created_at=CURRENT_TIMESTAMP", (product_id, user["id"], body.rating, body.comment.strip()))
            row = conn.execute("SELECT id FROM reviews WHERE product_id=%s AND user_id=%s", (product_id, user["id"])).fetchone()
            return self._review_payload(conn, row["id"])

    def reply_review(self, review_id, body, user):
        with self.db.connect() as conn:
            row = conn.execute("SELECT r.product_id,p.seller_id FROM reviews r JOIN products p ON p.id=r.product_id WHERE r.id=%s", (review_id,)).fetchone()
            if not row:
                raise HTTPException(404, "Không tìm thấy đánh giá")
            if user["role"] != "admin" and row["seller_id"] != user["id"]:
                raise HTTPException(403, "Bạn chỉ có thể phản hồi đánh giá sản phẩm của cửa hàng mình")
            conn.execute("UPDATE reviews SET seller_reply=%s,seller_replied_at=CURRENT_TIMESTAMP WHERE id=%s", (body.seller_reply.strip(), review_id))
            return self._review_payload(conn, review_id)

    @staticmethod
    def _review_payload(conn, review_id):
        row = conn.execute("SELECT r.*,u.full_name FROM reviews r JOIN users u ON u.id=r.user_id WHERE r.id=%s", (review_id,)).fetchone()
        return dict(row)

    def checkout(self, body, user):
        self.delete_expired_unpaid_orders()
        quantities = {}
        for line in body.items:
            quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
        with self.db.connect() as conn:
            products, total = [], 0.0
            for product_id, quantity in quantities.items():
                row = conn.execute("SELECT id,name,price,stock FROM products WHERE id=%s", (product_id,)).fetchone()
                if not row:
                    raise HTTPException(404, f"Không tìm thấy sản phẩm mã {product_id}")
                if row["stock"] < quantity:
                    raise HTTPException(409, f"Sản phẩm {row['name']} không đủ tồn kho")
                products.append((row, quantity)); total += row["price"] * quantity
            if total <= 0:
                raise HTTPException(422, "Tổng tiền đơn hàng phải lớn hơn 0")
            cur = conn.execute("INSERT INTO orders(user_id,shipping_address,phone,total,status,payment_status) VALUES(%s,%s,%s,%s,'pending','unpaid')", (user["id"], body.shipping_address.strip(), body.phone.strip(), total))
            order_id = cur.lastrowid
            for row, quantity in products:
                conn.execute("UPDATE products SET stock=stock-%s WHERE id=%s", (quantity, row["id"]))
                conn.execute("INSERT INTO order_items(order_id,product_id,product_name,quantity,unit_price) VALUES(%s,%s,%s,%s,%s)", (order_id, row["id"], row["name"], quantity, row["price"]))
        return {"id": order_id, "total": total, "status": "pending", "payment_status": "unpaid", "items": len(products)}

    def orders(self, user):
        self.delete_expired_unpaid_orders()
        with self.db.connect() as conn:
            if user["role"] == "admin":
                rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
            else:
                rows = conn.execute("SELECT * FROM orders WHERE user_id=%s ORDER BY id DESC", (user["id"],)).fetchall()
            result = []
            for row in rows:
                item = dict(row)
                item["items"] = [dict(line) for line in conn.execute("SELECT product_name,quantity,unit_price FROM order_items WHERE order_id=%s", (row["id"],)).fetchall()]
                result.append(item)
        return result


store_service = StoreService()
