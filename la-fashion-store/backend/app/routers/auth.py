from fastapi import APIRouter, Depends

from ..schemas import LoginIn, PasswordRecoveryIn, RegisterIn
from ..services.auth import auth_service, current_user

router = APIRouter(prefix="/api/auth", tags=["Tài khoản"])


@router.post("/register", status_code=201)
def register(body: RegisterIn):
    return auth_service.register(body)


@router.post("/login")
def login(body: LoginIn):
    return auth_service.login(body)


@router.post("/password/recover")
def recover_password(body: PasswordRecoveryIn):
    return auth_service.recover_password(body)


@router.post("/recovery-code")
def create_recovery_code(user: dict = Depends(current_user)):
    return auth_service.create_recovery_code(user)


@router.get("/me")
def who_am_i(user: dict = Depends(current_user)):
    return user
