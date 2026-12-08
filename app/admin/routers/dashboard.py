"""Роутер главной панели администратора (дашборд)."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette import status

from app.admin import templates
from app.admin.auth import SESSION_COOKIE_NAME, decode_session_token
from app.admin.dependencies import get_db
from app.admin.services.dashboard import get_dashboard_stats
from app.admin.statuses import STATUS_LABELS
from app.config import settings
from app.models.admin import Admin
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


async def get_current_admin_or_redirect(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Admin | RedirectResponse:
    """Возвращает администратора или RedirectResponse на страницу входа.

    Используется для HTML-страниц: вместо вызова 401 выполняется
    перенаправление на /auth/login.
    """
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not session_token:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)

    payload = decode_session_token(session_token)
    if payload is None:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)

    username = payload.get("sub")
    if not username:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)

    result = await db.execute(select(Admin).where(Admin.username == username))
    admin = result.scalar_one_or_none()
    if admin is None or not admin.is_active:
        return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)

    return admin


@router.get("/dashboard", response_class=HTMLResponse, response_model=None)
async def dashboard(
    request: Request,
    current_admin: Admin | RedirectResponse = Depends(get_current_admin_or_redirect),
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse | RedirectResponse:
    """Главная страница панели администратора со статистикой."""
    if isinstance(current_admin, RedirectResponse):
        return current_admin

    stats = await get_dashboard_stats()
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "request": request,
            "brand_name": settings.BRAND_NAME,
            "organizer_name": settings.ORGANIZER_NAME,
            "admin_username": current_admin.username,
            "stats": stats,
            "status_labels": STATUS_LABELS,
        },
    )
