from fastapi import APIRouter, Depends, HTTPException

from ..schemas import CheckoutIn
from ..services.auth import current_user
from ..services.payment import payment_service
from ..services.store import store_service

router = APIRouter(prefix="/api/orders", tags=["Đơn hàng"])


@router.post("", status_code=201)
def checkout(body: CheckoutIn, user: dict = Depends(current_user)):
    payment_service.ensure_configured()
    order = store_service.checkout(body, user)
    order["payment"] = payment_service.checkout_form(order, user)
    return order


@router.get("")
def list_orders(user: dict = Depends(current_user)):
    return store_service.orders(user)


@router.post("/{order_id}/payment")
def retry_payment(order_id: int, user: dict = Depends(current_user)):
    payment_service.ensure_configured()
    store_service.delete_expired_unpaid_orders()
    with store_service.db.connect() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id=%s", (order_id,)).fetchone()
    if not row or (user["role"] != "admin" and row["user_id"] != user["id"]):
        raise HTTPException(404, "Không tìm thấy đơn hàng")
    order = dict(row)
    if order.get("payment_status") == "paid":
        raise HTTPException(409, "Đơn hàng đã được thanh toán")
    order["payment"] = payment_service.checkout_form(order, user)
    return order
