from fastapi import APIRouter, Depends, BackgroundTasks, status
from fastapi.responses import HTMLResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db

from app.schema import *
from admin.schema.admin_schema import *
from app.services import LoginServices, LoginServicesAdmin



auth_router = APIRouter()
auth_router_admin = APIRouter()


# ==============================================================================
# Auth Management User API
# ==============================================================================

@auth_router.post("/register", response_model=GlobalResponse)
async def register(
    payload: RegisterRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    registrationService = RegistrationService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return await registrationService.register(payload=payload)


@auth_router.post("/register-verification", response_model=GlobalResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: PhoneEmailVerificationRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    registrationService = RegistrationService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return await registrationService.register_verification(payload=payload)


@auth_router.post("/register/resend-otp", response_model=GlobalResponse)
async def resend_registration_otp(
    payload: RegistrationOTPResendRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    registrationService = RegistrationService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    return await registrationService.resend_otp(payload=payload)


@auth_router.post("/google-login")
async def google_login(
    payload: GoogleLoginRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    google0auth = GoogleOauth(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return google0auth.google_login(payload=payload)


@auth_router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """User login endpoint."""
    loginServices = LoginServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return await loginServices.login(payload=payload)


@auth_router.post("/login-verification")
async def login(
    payload: LoginVerificationRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """User login endpoint."""
    loginServices = LoginServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return await loginServices.login_verification(payload=payload)


@auth_router.post("/login/resend-otp", response_model=GlobalResponse)
async def resend_login_otp(
    payload: LoginOTPResendRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    loginServices = LoginServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return await loginServices.resend_login_otp(payload=payload)


@auth_router.post("/forget-password")
def reset_password(
    payload: ForgetPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    passwordService = PasswordService(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return passwordService.forget_password(payload=payload)


@auth_router.get("/forget-password/{password_token}", response_class=HTMLResponse)
def reset_password_page(
    request: Request, 
    password_token: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    passwordService = PasswordService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return passwordService.reset_password_page(password_token=password_token)


@auth_router.post("/set-password")
def set_password(
    payload: ResetPasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    passwordService = PasswordService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return passwordService.set_password(payload=payload)



# ==============================================================================
# Auth Management Admin API
# ==============================================================================

@auth_router_admin.post("/login", response_model=GlobalResponse)
async def admin_login(
    payload: AdminLoginRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    return LoginServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).admin_login(payload=payload)



# ==============================================================================
# ==============================================================================
