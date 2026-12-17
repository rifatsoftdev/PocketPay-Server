from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import  RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path



template_router = APIRouter()


template_router.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
TMP_DIR = Path("uploads/tmp")





# ==============================================================================

@template_router.get("/terms-and-conditions")
async def terms_and_conditions(request: Request):
    return templates.TemplateResponse(
            request=request,
            name="terms_and_conditions.html",
            context={}
        )




# ==============================================================================

@template_router.get("/admin")
async def admin_dashboard():
    return RedirectResponse("/admin/dashboard")



# ==============================================================================

@template_router.get("/admin/login")
async def admin_login(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="admin_login.html",
        context={}
    )



@template_router.get("/admin/dashboard")
async def admin_dashboard(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")
    
    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render dashboard template
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={}
    )
    




# ==============================================================================

@template_router.get("/admin/users")
async def admin_users(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render users template
    return templates.TemplateResponse(
            request=request,
            name="users.html",
            context={}
        )




# ==============================================================================

@template_router.get("/admin/transactions")
async def admin_transactions(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render transactions template
    return templates.TemplateResponse(
        request=request,
        name="transactions.html",
        context={}
    )


@template_router.get("/admin/transaction-fees")
async def admin_transaction_fees(request: Request):
    access_token = request.cookies.get("admin_access_token")
    if not access_token:
        return RedirectResponse("/admin/login")

    return templates.TemplateResponse(
        request=request,
        name="transaction_fees.html",
        context={},
    )




# ==============================================================================

@template_router.get("/admin/wallets")
async def admin_wallets(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render wallets template
    return templates.TemplateResponse(
        request=request,
        name="wallets.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/donations/create")
async def admin_donation_create(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Render donation create template
    return templates.TemplateResponse(
        request=request,
        name="donation_manager.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/education-institutes")
async def admin_education_institutes(request: Request):
    if not request.cookies.get("admin_access_token"):
        return RedirectResponse("/admin/login")
    return templates.TemplateResponse(
        request=request,
        name="education_institutes.html",
        context={},
    )


@template_router.get("/admin/countries")
async def admin_countries(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    return templates.TemplateResponse(
        request=request,
        name="country_manage.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/bill-providers")
async def admin_bill_providers(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render bill providers template
    return templates.TemplateResponse(
        request=request,
        name="bill_provider.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/mobile-operators")
async def admin_mobile_operators(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    # Render mobile operators template
    return templates.TemplateResponse(
        request=request,
        name="mobile_operators.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/offers")
async def admin_offers(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Add token to headers for API calls
    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    return templates.TemplateResponse(
        request=request,
        name="offer_manage.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/kyc-requests")
async def admin_kyc_requests(request: Request):
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        return RedirectResponse("/admin/login")

    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    return templates.TemplateResponse(
        request=request,
        name="kyc_requests.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/delete-account-requests")
async def admin_delete_account_requests(request: Request):
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        return RedirectResponse("/admin/login")

    request.headers.__dict__["_list"].append(
        (b"authorization", f"Bearer {access_token}".encode())
    )

    return templates.TemplateResponse(
        request=request,
        name="delete_account_requests.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/profile")
async def admin_profile(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Render profile template
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/admins/create")
async def admin_create(request: Request):
    # Check if admin is logged in via cookie or token
    access_token = request.cookies.get("admin_access_token")

    if not access_token:
        # Redirect to login page if not authenticated
        return RedirectResponse("/admin/login")

    # Render create admin template
    return templates.TemplateResponse(
        request=request,
        name="admin_create.html",
        context={}
    )




# ==============================================================================

@template_router.get("/admin/create")
async def admin_create_legacy(request: Request):
    # Legacy GET route to avoid 405 when visiting /admin/create in browser
    return RedirectResponse("/admin/admins/create")




# ==============================================================================
# ==============================================================================
