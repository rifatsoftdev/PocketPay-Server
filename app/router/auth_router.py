from fastapi import APIRouter, Depends, BackgroundTasks, status
from fastapi.responses import HTMLResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db

from app.schema import (
    GlobalResponse, FCMTokenRequest, ForgetPasswordRequest, GoogleLoginRequest,
    LoginRequest, RegisterRequest, OTPRequest, VerifyOTPRequest,
    ChangePasswordRequest, CancelDeleteAccountRequest, LinkGoogleAccountRequest,
    DeleteAccountRequest, ResetPasswordRequest, TOTPSetupRequest,
    AccessTokenRequest, PhoneEmailVerificationRequest, LoginVerificationRequest,
    LoginOTPResendRequest, RegistrationOTPResendRequest, ChangeEmailRequest,
    ChangePhoneRequest, VerifyContactChangeRequest
)
from app.services import (
    GoogleOauth, LoginServices, RegistrationService, PasswordService, AccountServices
)




auth_router = APIRouter()




# ==============================================================================

@auth_router.post("/change-email", response_model=GlobalResponse)
async def change_email(
    payload: ChangeEmailRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.change_email(payload=payload)




# ==============================================================================

@auth_router.post("/change-email/verify", response_model=GlobalResponse)
async def verify_email_change(
    payload: VerifyContactChangeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.verify_email_change(otp=payload.otp)




# ==============================================================================

@auth_router.post("/change-phone", response_model=GlobalResponse)
async def change_phone(
    payload: ChangePhoneRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.change_phone(payload=payload)




# ==============================================================================

@auth_router.post("/change-phone/verify", response_model=GlobalResponse)
async def verify_phone_change(
    payload: VerifyContactChangeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.verify_phone_change(otp=payload.otp)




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




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

@auth_router.post("/logout")
async def logout(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return accountServices.logout()




# ==============================================================================

@auth_router.post("/logout-all")
def logout_all(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return accountServices.logout_all()




# ==============================================================================

@auth_router.post("/send-otp", response_model=GlobalResponse)
async def send_otp(
    payload: OTPRequest, 
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return accountServices.send_otp(payload=payload)




# ==============================================================================

@auth_router.post("/verify-otp", response_model=GlobalResponse)
async def verify_otp(
    payload: VerifyOTPRequest, 
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return await accountServices.verify_otp(payload=payload)




# ==============================================================================

@auth_router.post("/send-fcm-token")
async def receive_fcm_token(
    payload: FCMTokenRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return accountServices.receive_fcm_token(payload=payload)




# ==============================================================================

@auth_router.post("/refresh-access-token")
async def access_token(
    payload: AccessTokenRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return accountServices.refresh_access_token(payload=payload)




# ==============================================================================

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




# ==============================================================================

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




# ==============================================================================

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

@auth_router.post("/delete-account")
def delete_account(
    payload: DeleteAccountRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    accountServices = AccountServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return accountServices.delete_account(payload=payload)




# ==============================================================================

# @auth_router.post("/cancel-delete")
# def cancel_delete_account(
#     payload: CancelDeleteAccountRequest,
#     request: Request,
#     background_tasks: BackgroundTasks,
#     db: Session = Depends(get_db)
# ):
#     accountServices = AccountServices(
#         db=db,
#         background_tasks=background_tasks,
#         request=request,
#     )

#     return accountServices.cancel_delete_account(payload=payload)




# ==============================================================================

@auth_router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    passwordService = PasswordService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return passwordService.change_password(payload=payload)




# ==============================================================================

@auth_router.post("/link-google")
def link_google(
    payload: LinkGoogleAccountRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    googleOauth = GoogleOauth()

    return googleOauth.link_google(
        payload=payload,
        request=request,
        background_tasks=background_tasks,
        db=db
    )




# ==============================================================================
# ==============================================================================
