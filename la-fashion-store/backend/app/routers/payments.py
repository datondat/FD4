"""Payment gateway callbacks."""
from fastapi import APIRouter, Header, Request

from ..services.payment import payment_service

router=APIRouter(prefix="/api/payments",tags=["Thanh toán"])


@router.post("/sepay/ipn")
async def sepay_ipn(request:Request,x_secret_key:str|None=Header(None)):
    payload=await request.json()
    return payment_service.receive_ipn(payload,x_secret_key or "")
