"""Conversation and message persistence for buyer/seller chat."""
from fastapi import HTTPException

from ..database import database


class ChatService:
    def __init__(self, db=database):
        self.db = db

    @staticmethod
    def can_access(conversation_id, user):
        with database.connect() as conn:
            row = conn.execute("SELECT buyer_id,seller_id FROM chat_conversations WHERE id=%s", (conversation_id,)).fetchone()
        return bool(row and (user["role"] == "admin" or user["id"] in (row["buyer_id"], row["seller_id"])))

    def start_conversation(self, product_id, user):
        with self.db.connect() as conn:
            product = conn.execute("SELECT id,name,seller_id FROM products WHERE id=%s", (product_id,)).fetchone()
            if not product:
                raise HTTPException(404, "Không tìm thấy sản phẩm")
            seller_id = product["seller_id"]
            if not seller_id:
                raise HTTPException(409, "Sản phẩm này chưa có người bán nhận tư vấn trực tiếp")
            if seller_id == user["id"]:
                raise HTTPException(400, "Bạn không thể chat với chính cửa hàng của mình")
            conn.execute("INSERT IGNORE INTO chat_conversations(product_id,buyer_id,seller_id) VALUES(%s,%s,%s)", (product_id, user["id"], seller_id))
            row = conn.execute("SELECT id FROM chat_conversations WHERE product_id=%s AND buyer_id=%s AND seller_id=%s", (product_id, user["id"], seller_id)).fetchone()
        return self.conversation(row["id"], user)

    def conversations(self, user):
        if user["role"] == "admin":
            clause, params = "", ()
        else:
            clause, params = "WHERE c.buyer_id=%s", (user["id"],)
        with self.db.connect() as conn:
            rows = conn.execute(f"""SELECT c.id,c.product_id,p.name product_name,c.buyer_id,b.full_name buyer_name,
                c.seller_id,s.full_name seller_name,c.created_at,c.updated_at,
                (SELECT body FROM chat_messages m WHERE m.conversation_id=c.id ORDER BY m.id DESC LIMIT 1) last_message
                FROM chat_conversations c JOIN products p ON p.id=c.product_id
                JOIN users b ON b.id=c.buyer_id JOIN users s ON s.id=c.seller_id
                {clause} ORDER BY c.updated_at DESC,c.id DESC""", params).fetchall()
        result=[]
        for row in rows:
            item=dict(row)
            item["other_name"] = item["buyer_name"] if user["role"] == "admin" else item["seller_name"]
            result.append(item)
        return result

    def conversation(self, conversation_id, user):
        with self.db.connect() as conn:
            row=conn.execute("""SELECT c.id,c.product_id,p.name product_name,c.buyer_id,b.full_name buyer_name,
                c.seller_id,s.full_name seller_name,c.created_at,c.updated_at
                FROM chat_conversations c JOIN products p ON p.id=c.product_id
                JOIN users b ON b.id=c.buyer_id JOIN users s ON s.id=c.seller_id WHERE c.id=%s""",(conversation_id,)).fetchone()
        if not row:
            raise HTTPException(404,"Không tìm thấy cuộc trò chuyện")
        if user["role"] != "admin" and user["id"] != row["buyer_id"]:
            raise HTTPException(403,"Chỉ người mua và chủ cửa hàng mới được xem cuộc trò chuyện này")
        return dict(row)

    def messages(self, conversation_id, user):
        self.conversation(conversation_id,user)
        with self.db.connect() as conn:
            rows=conn.execute("SELECT id,conversation_id,sender_id,body,created_at FROM chat_messages WHERE conversation_id=%s ORDER BY id",(conversation_id,)).fetchall()
        return [dict(row) for row in rows]

    def save_message(self, conversation_id, user, body):
        body=" ".join(str(body or "").split())
        if not body:
            raise HTTPException(422,"Tin nhắn không được để trống")
        if len(body)>2000:
            raise HTTPException(422,"Tin nhắn tối đa 2.000 ký tự")
        self.conversation(conversation_id,user)
        with self.db.connect() as conn:
            cur=conn.execute("INSERT INTO chat_messages(conversation_id,sender_id,body) VALUES(%s,%s,%s)",(conversation_id,user["id"],body))
            conn.execute("UPDATE chat_conversations SET updated_at=CURRENT_TIMESTAMP WHERE id=%s",(conversation_id,))
            row=conn.execute("SELECT id,conversation_id,sender_id,body,created_at FROM chat_messages WHERE id=%s",(cur.lastrowid,)).fetchone()
        return dict(row)


chat_service=ChatService()
