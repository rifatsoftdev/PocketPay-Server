from fastapi import APIRouter, Depends, BackgroundTasks, status
from fastapi.responses import HTMLResponse
from fastapi.requests import Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db

from app.schema import *
from admin.schema.admin_schema import *
from app.services import AccountServices, PasswordService, GoogleOauth



account_router = APIRouter()
account_router_admin = APIRouter()


# ==============================================================================
# Account Management User API
# ==============================================================================

@account_router.post("/logout")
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


@account_router.post("/logout-all")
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


@account_router.post("/change-email", response_model=GlobalResponse)
async def change_email(
    payload: ChangeEmailRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.change_email(payload=payload)


@account_router.post("/change-email/verify", response_model=GlobalResponse)
async def verify_email_change(
    payload: VerifyContactChangeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.verify_email_change(otp=payload.otp)


@account_router.post("/change-phone", response_model=GlobalResponse)
async def change_phone(
    payload: ChangePhoneRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.change_phone(payload=payload)


@account_router.post("/change-phone/verify", response_model=GlobalResponse)
async def verify_phone_change(
    payload: VerifyContactChangeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    account_services = AccountServices(db=db, background_tasks=background_tasks, request=request)
    return await account_services.verify_phone_change(otp=payload.otp)


@account_router.post("/send-fcm-token")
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


@account_router.post("/refresh-access-token")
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


@account_router.post("/delete-account")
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


@account_router.post("/change-password")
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


@account_router.post("/link-google")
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
# Account Management Admin API
# ==============================================================================

@account_router_admin.post("/logout")
async def admin_logout(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    return AdminManagementServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    ).admin_logout()


@account_router_admin.post("/refresh-access-token", response_model=GlobalResponse)
async def refresh_access_token(
    payload: AdminRefreshTokenRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    return AdminManagementServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).refresh_access_token(payload=payload)



