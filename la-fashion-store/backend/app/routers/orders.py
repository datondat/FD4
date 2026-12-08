from fastapi import APIRouter, Depends

from ..schemas import CheckoutIn
from ..services.auth import current_user
from ..services.store import store_service

router = APIRouter(prefix="/api/orders", tags=["Đơn hàng"])


@router.post("", status_code=201)
def checkout(body: CheckoutIn, user: dict = Depends(current_user)):
    return store_service.checkout(body, user)


@router.get("")
def list_orders(user: dict = Depends(current_user)):
    return store_service.orders(user)
