from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.templating import Jinja2Templates


template_router = APIRouter()
templates = Jinja2Templates(directory="templates")
ADMIN_INDEX = Path("static/admin/index.html")


@template_router.get("/terms-and-conditions")
async def terms_and_conditions(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="terms_and_conditions.html",
        context={},
    )


@template_router.get("/admin")
async def admin_root():
    return RedirectResponse("/admin/dashboard", status_code=307)


@template_router.get("/admin/{path:path}")
async def admin_spa(request: Request, path: str):
    # The React app owns admin pages; API routes are registered before this router.
    if not ADMIN_INDEX.is_file():
        raise HTTPException(
            status_code=503,
            detail="Admin frontend build is missing. Run npm install && npm run build in admin-frontend.",
        )
    return FileResponse(ADMIN_INDEX, media_type="text/html")
