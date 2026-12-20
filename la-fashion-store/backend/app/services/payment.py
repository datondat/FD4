"""SePay hosted checkout signing and authenticated IPN processing."""
import base64
import hashlib
import hmac
import os
import secrets
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException

from ..database import database


class PaymentService:
    SIGNED_FIELDS = (
        "order_amount", "merchant", "currency", "operation", "order_description",
        "order_invoice_number", "customer_id", "payment_method", "success_url",
        "error_url", "cancel_url",
    )

    @staticmethod
    def environment():
        return os.getenv("SEPAY_ENV", "sandbox").strip().lower()

    @staticmethod
    def ensure_configured():
        if not os.getenv("SEPAY_MERCHANT_ID") or not os.getenv("SEPAY_SECRET_KEY"):
            raise HTTPException(503, "Thanh toán SePay chưa được cấu hình. Hãy đặt SEPAY_MERCHANT_ID và SEPAY_SECRET_KEY trên máy chủ.")
        if not os.getenv("SEPAY_IPN_SECRET"):
            raise HTTPException(503, "Thiếu SEPAY_IPN_SECRET để xác thực thông báo thanh toán.")
        if PaymentService.environment() not in ("sandbox", "production"):
            raise HTTPException(500, "SEPAY_ENV chỉ nhận sandbox hoặc production.")
        public_url=os.getenv("STORE_PUBLIC_URL", "http://localhost:5173").rstrip("/")
        if PaymentService.environment()=="production" and not public_url.startswith("https://"):
            raise HTTPException(500,"STORE_PUBLIC_URL cần là HTTPS public để nhận IPN và callback production")

    @staticmethod
    def _signature(fields, secret):
        parts=[f"{name}={fields[name]}" for name in PaymentService.SIGNED_FIELDS if fields.get(name) not in (None, "", 0, "0")]
        digest=hmac.new(secret.encode(), ",".join(parts).encode("utf-8"), hashlib.sha256).digest()
        return base64.b64encode(digest).decode("ascii")

    def checkout_form(self, order, user):
        self.ensure_configured()
        invoice=order.get("payment_invoice") or f"LA{order['id']}{secrets.token_hex(3).upper()}"
        public_url=os.getenv("STORE_PUBLIC_URL", "http://localhost:5173").rstrip("/")
        if self.environment()=="production" and not public_url.startswith("https://"):
            raise HTTPException(500,"STORE_PUBLIC_URL cần là HTTPS public để nhận IPN và callback production")
        fields={
            "order_amount": str(int(Decimal(str(order["total"])).quantize(Decimal("1")))),
            "merchant": os.environ["SEPAY_MERCHANT_ID"],
            "currency": "VND",
            "operation": "PURCHASE",
            "order_description": f"Thanh toan don LA Fashion {order['id']}",
            "order_invoice_number": invoice,
            "customer_id": str(user["id"]),
            "payment_method": "BANK_TRANSFER",
            "success_url": f"{public_url}/?payment=success&order_id={order['id']}",
            "error_url": f"{public_url}/?payment=error&order_id={order['id']}",
            "cancel_url": f"{public_url}/?payment=cancel&order_id={order['id']}",
            "lang": "vi",
        }
        fields["signature"]=self._signature(fields,os.environ["SEPAY_SECRET_KEY"])
        action="https://pay-sandbox.sepay.vn/v1/checkout/init" if self.environment()=="sandbox" else "https://pay.sepay.vn/v1/checkout/init"
        with database.connect() as conn:
            conn.execute("UPDATE orders SET payment_invoice=%s,payment_status='unpaid',payment_method='sepay' WHERE id=%s",(invoice,order["id"]))
        return {"provider":"sepay","action":action,"fields":fields,"invoice":invoice}

    def receive_ipn(self, payload, secret_header):
        expected=os.getenv("SEPAY_IPN_SECRET", "")
        if not expected or not hmac.compare_digest(secret_header or "", expected):
            raise HTTPException(401,"Thông báo thanh toán không hợp lệ")
        event_type=payload.get("notification_type")
        if event_type!="ORDER_PAID":
            return {"success":True,"ignored":True}
        data=payload.get("order") or {}
        invoice=data.get("order_invoice_number")
        transaction=payload.get("transaction") or {}
        if (not invoice or data.get("order_status")!="CAPTURED" or data.get("order_currency")!="VND"
                or transaction.get("transaction_status") not in (None, "APPROVED")
                or transaction.get("transaction_currency") not in (None, "VND")):
            raise HTTPException(400,"Thông tin thanh toán chưa hợp lệ")
        try:
            amount=Decimal(str(data.get("order_amount"))).quantize(Decimal("0.01"))
        except (InvalidOperation,TypeError):
            raise HTTPException(400,"Số tiền thanh toán không hợp lệ")
        tx=transaction
        event_id=str(tx.get("id") or tx.get("transaction_id") or data.get("id") or f"{invoice}:{payload.get('timestamp','')}")
        with database.connect() as conn:
            order=conn.execute("SELECT id,total,payment_status FROM orders WHERE payment_invoice=%s FOR UPDATE",(invoice,)).fetchone()
            if not order:
                raise HTTPException(404,"Không tìm thấy đơn hàng thanh toán")
            expected_amount=Decimal(str(order["total"])).quantize(Decimal("0.01"))
            if amount!=expected_amount:
                raise HTTPException(400,"Số tiền IPN không khớp đơn hàng")
            transaction_amount=tx.get("transaction_amount")
            if transaction_amount is not None and Decimal(str(transaction_amount)).quantize(Decimal("0.01"))!=expected_amount:
                raise HTTPException(400,"Số tiền giao dịch không khớp đơn hàng")
            if conn.execute("SELECT 1 FROM payment_events WHERE provider_event_id=%s",(event_id,)).fetchone():
                return {"success":True,"duplicate":True}
            conn.execute("INSERT INTO payment_events(provider,provider_event_id,order_id) VALUES('sepay',%s,%s)",(event_id,order["id"]))
            if order["payment_status"]!="paid":
                conn.execute("UPDATE orders SET payment_status='paid',payment_reference=%s,paid_at=CURRENT_TIMESTAMP WHERE id=%s",(str(tx.get("transaction_id") or tx.get("id") or ""),order["id"]))
        return {"success":True}


payment_service=PaymentService()
