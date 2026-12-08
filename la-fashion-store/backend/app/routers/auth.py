from fastapi import APIRouter, Depends

from ..schemas import LoginIn, RegisterIn
from ..services.auth import auth_service, current_user

router = APIRouter(prefix="/api/auth", tags=["Tài khoản"])


@router.post("/register", status_code=201)
def register(body: RegisterIn):
    return auth_service.register(body)


@router.post("/login")
def login(body: LoginIn):
    return auth_service.login(body)


@router.get("/me")
def who_am_i(user: dict = Depends(current_user)):
    return user
