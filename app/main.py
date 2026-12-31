import os

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, status, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from sqlalchemy.orm import Session

from app.core.db.database import SessionLocal, get_db
from app.core.firebase.firebase import initialize_firebase
from app.core.logger import app_logger
from app.core.redis.config import redis_client

from app.constants import ENV
from app.middleware import UserAuthMiddleware, AdminAuthMiddleware

from app.router.account_router import account_router, account_router_admin
from app.router.admin_bill_provider_router import admin_bill_provider_router
from app.router.agent_router import agent_router
from app.router.auth_router import auth_router, auth_router_admin
from app.router.bank_router import admin_bank_router, bank_router
from app.router.bill_provider_router import bill_provider_router
from app.router.bill_provider_router import bill_router
from app.router.country_router import country_router, country_router_admin
from app.router.dev_router import dev_router, dev_router_admin
from app.router.donation_router import donation_router
from app.router.education_router import education_router, education_router_admin
from app.router.merchant_router import merchant_router
from app.router.offer_router import offer_router, offer_router_admin
from app.router.qr_router import qr_router
from app.router.mobile_operator_router import mobile_operator_router, mobile_operator_router_admin
from app.router.settings_router import settings_router
from app.router.template_router import template_router
from app.router.transaction_fee_router import transaction_fee_router
from app.router.tfa_router import tfa_router
from app.router.user_router import user_router
from app.router.wallet_router import wallet_router
from app.router.websocket_router import websocket_router

from app.schema import GlobalResponse
from app.services.setup.setup_services import SetupServices



app_logger.info("Main module processing started")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    app.state.redis = redis_client
    await redis_client.ping()
    db = SessionLocal()

    initialize_firebase()

    try:
        setup_services = SetupServices(
            db=db,
            background_tasks=None,
            request=None,
        )

        if all([
            ENV.DEFAULT_ADMIN_EMAIL,
            ENV.DEFAULT_ADMIN_PASSWORD,
            ENV.DEFAULT_ADMIN_NAME
        ]):
            setup_services.create_default_admin(
                email_address=ENV.DEFAULT_ADMIN_EMAIL,
                password=ENV.DEFAULT_ADMIN_PASSWORD,
                full_name=ENV.DEFAULT_ADMIN_NAME
            )
        else:
            app_logger.info("Default admin skipped: "
                            "DEFAULT_ADMIN_EMAIL, DEFAULT_ADMIN_PASSWORD, "
                            "or DEFAULT_ADMIN_NAME is missing.")

        setup_services.add_default_countries()
        setup_services.create_default_user(
            email=ENV.DEFAULT_USER_EMAIL,
            password=ENV.DEFAULT_USER_PASSWORD,
            full_name=ENV.DEFAULT_USER_NAME
        )
        setup_services.seed_transaction_fees()
        setup_services.create_settings()

    finally:
        db.close()

    yield

    # Shutdown
    # os.system('find . -type d -name "__pycache__" -exec rm -rf {} +')
    await redis_client.aclose()
    app_logger.info("Shutting down application... Cleaning up resources if needed.")


# create FastAPI
app = FastAPI(
    title="PocketPay API",
    description="A complete digital wallet and payment solution",
    version=ENV.SERVER_VERSION,
    docs_url="/docs",
    lifespan=lifespan,
)


# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ENV.SERVER_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=ENV.SERVER_ALLOW_HEADERS
)

# User Auth Middleware
app.add_middleware(
    UserAuthMiddleware,
    public_paths=[
        # Authentication
        "/auth/register",
        "/auth/register-verification",
        "/auth/login/resend-otp",
        "/auth/login",
        "/auth/login-verification",
        "/auth//register/resend-otp"
        "/auth/google-login",
        "/auth/refresh-access-token",

        # Password recovery
        "/auth/forget-password",
        "/auth/forget-password/",
        "/auth/set-password",
        "/forget-password/",

        # General
        "/country/counties",
    ],
    protected_prefixes=[
        "/agent",
        "/auth",
        "/bank",
        "/bill",
        "/bill-provider",
        "/country",
        "/dev",
        "/donation",
        "/history",
        "/merchant",
        "/offer",
        "/qr",
        "/recharge",
        "/tfa",
        "/user",
        "/wallet",
    ]
)

# Admin Auth Middleware
app.add_middleware(
    AdminAuthMiddleware,
    public_paths=[
        "/admin/login",
        "/admin/refresh-access-token",
    ],
    protected_prefixes=[
        "/admin",
    ]
)


# Static Files
templates = Jinja2Templates(directory="templates")
TMP_DIR = Path("uploads/tmp")


# Custom exception handlers
@app.exception_handler(404)
async def custom_404_handler(request: Request, exc: HTTPException):
    message = exc.detail if getattr(exc, "detail", None) else "Not Found"

    if any(
        request.url.path == prefix or request.url.path.startswith(f"{prefix}/")
        for prefix in ("/agent", "/merchant", "/bill-provider")
    ):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": message}
        )

    return HTMLResponse(
        content=templates.get_template("404.html").render(request=request, message=message),
        status_code=status.HTTP_404_NOT_FOUND
    )

# Custom exception handlers
@app.exception_handler(Exception)
async def server_exception_handler(request: Request, exc: Exception):
    return HTMLResponse(
        content=templates.get_template("500.html").render(request=request, message=str(exc)),
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
    )


# ==============================================================================

@app.get("/")
async def root(request: Request):
    return GlobalResponse(
        success=True,
        message="Welcome to PocketPay API",
        data={
            "app": "PocketPay",
            "version": ENV.SERVER_VERSION,
            "description": "A complete digital wallet and payment solution"
        }
    )


# ==============================================================================

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse("static/favicon.ico")

    

# Include routers
app.include_router(account_router_admin, prefix="/admin/account", tags=["Account Admin API"])            # check
app.include_router(auth_router_admin, prefix="/admin/auth", tags=["Authentication Admin API"])            # check
app.include_router(admin_bank_router, prefix="/admin/banks", tags=["Admin Banks API"])
app.include_router(country_router_admin, prefix="/admin/countries", tags=["Admin Countries API"])
app.include_router(dev_router_admin, prefix="/admin/dev", tags=["Dev Management Admin API"])
app.include_router(education_router_admin, prefix="/admin/education", tags=["Education Fee Admin API"])
app.include_router(mobile_operator_router_admin, prefix="/admin/mobile-operator", tags=["Mobile Operator Admin API"])   # check
app.include_router(offer_router_admin, prefix="/admin/offer", tags=["Offers Management Admin API"])

app.include_router(settings_router, prefix="/admin/settings", tags=["Admin Settings"]) # check
app.include_router(transaction_fee_router, prefix="/admin/transaction-fees", tags=["Admin Transaction Fees"])
app.include_router(admin_bill_provider_router, prefix="/admin/bill-providers/api", tags=["Admin Bill Providers"])


app.include_router(account_router, prefix="/account", tags=["Account User API"])            # check
app.include_router(auth_router, prefix="/auth", tags=["Authentication User API"])
app.include_router(bank_router, prefix="/bank", tags=["Bank Management User API"])
app.include_router(country_router, prefix="/country", tags=["Countries User API"])
app.include_router(dev_router, prefix="/dev", tags=["Dev Management User API"])                 # check
app.include_router(education_router, prefix="/education", tags=["Education Fee Payment User API"])
app.include_router(mobile_operator_router, prefix="/mobile-operator", tags=["Mobile Operator User API"])   # check
app.include_router(offer_router, prefix="/offer", tags=["Offers User API"])

app.include_router(agent_router, prefix="/agent", tags=["Agent Profile"])
app.include_router(bill_router, prefix="/bill", tags=["Bill Payment"])              # check
app.include_router(bill_provider_router, prefix="/bill-provider", tags=["Bill Provider Profile"])
app.include_router(donation_router, prefix="/donation", tags=["Donations"])         # check
app.include_router(merchant_router, prefix="/merchant", tags=["Merchant Profile"])
app.include_router(websocket_router, prefix="/ws", tags=["Notifications"])          # check
app.include_router(qr_router, prefix="/qr", tags=["Mack QR"])                       # check
app.include_router(template_router, prefix="", tags=["HTML Templates"])                  # check
app.include_router(tfa_router, prefix="/tfa", tags=["Two-Factor Authentication"])   # check
app.include_router(user_router, prefix="/user", tags=["User Data"])                 # check
app.include_router(wallet_router, prefix="/wallet", tags=["Wallet"])                # check




# ==============================================================================
# ==============================================================================
