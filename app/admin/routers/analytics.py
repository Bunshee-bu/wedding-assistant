"""Роутер страницы расширенной аналитики."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.admin import templates
from app.admin.routers.dashboard import get_current_admin_or_redirect
from app.admin.services.analytics import get_analytics
from app.config import settings
from app.models.admin import Admin

router = APIRouter()


@router.get("/analytics", response_class=HTMLResponse, response_model=None)
async def analytics_page(
    request: Request,
    current_admin: Admin | RedirectResponse = Depends(get_current_admin_or_redirect),
) -> HTMLResponse | RedirectResponse:
    """Отображает страницу аналитики для авторизованного администратора."""
    if isinstance(current_admin, RedirectResponse):
        return current_admin

    analytics = await get_analytics()
    return templates.TemplateResponse(
        request=request,
        name="analytics.html",
        context={
            "request": request,
            "brand_name": settings.BRAND_NAME,
            "organizer_name": settings.ORGANIZER_NAME,
            "admin_username": current_admin.username,
            "analytics": analytics,
        },
    )
