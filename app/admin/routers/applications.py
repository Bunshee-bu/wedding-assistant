"""Роутер управления заявками: список, детали, изменение статуса."""

from fastapi import APIRouter, Cookie, Depends, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette import status

from app.admin import templates
from app.admin.auth import (
    CSRF_COOKIE_NAME,
    generate_csrf_token,
    set_csrf_cookie,
    validate_csrf,
)
from app.admin.dependencies import get_current_admin
from app.admin.routers.dashboard import get_current_admin_or_redirect
from app.admin.services.applications import (
    get_application_by_id,
    list_applications,
    update_application_status,
)
from app.config import settings
from app.database import get_db
from app.models.admin import Admin
from app.models.application import ApplicationStatus
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()

# Человекочитаемые названия статусов
STATUS_LABELS = {
    ApplicationStatus.NEW: "Новая",
    ApplicationStatus.CONFIRMED: "Подтверждена",
    ApplicationStatus.IN_PROGRESS: "В работе",
    ApplicationStatus.COMPLETED: "Завершена",
    ApplicationStatus.CANCELLED: "Отменённая",
}

# Статусы, доступные для выбора в форме изменения
STATUSES_FOR_SELECT = [
    (ApplicationStatus.NEW, STATUS_LABELS[ApplicationStatus.NEW]),
    (ApplicationStatus.IN_PROGRESS, STATUS_LABELS[ApplicationStatus.IN_PROGRESS]),
    (ApplicationStatus.CONFIRMED, STATUS_LABELS[ApplicationStatus.CONFIRMED]),
    (ApplicationStatus.COMPLETED, STATUS_LABELS[ApplicationStatus.COMPLETED]),
    (ApplicationStatus.CANCELLED, STATUS_LABELS[ApplicationStatus.CANCELLED]),
]


@router.get("/applications", response_class=HTMLResponse, response_model=None)
async def applications_list(
    request: Request,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    current_admin: Admin | RedirectResponse = Depends(get_current_admin_or_redirect),
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse | RedirectResponse:
    """Отображает список заявок с поиском, фильтром, сортировкой и пагинацией."""
    if isinstance(current_admin, RedirectResponse):
        return current_admin

    result = await list_applications(
        page=page,
        page_size=page_size,
        search=search,
        status=status,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return templates.TemplateResponse(
        request=request,
        name="applications.html",
        context={
            "request": request,
            "brand_name": settings.BRAND_NAME,
            "admin_username": current_admin.username,
            "applications": result["applications"],
            "total": result["total"],
            "page": result["page"],
            "page_size": result["page_size"],
            "total_pages": result["total_pages"],
            "has_prev": result["has_prev"],
            "has_next": result["has_next"],
            "search": search or "",
            "status_filter": status or "",
            "status_labels": STATUS_LABELS,
            "statuses": ApplicationStatus.choices(),
            "sort_by": sort_by,
            "sort_order": sort_order,
        },
    )


@router.get("/applications/{application_id}", response_class=HTMLResponse, response_model=None)
async def application_detail(
    request: Request,
    response: Response,
    application_id: int,
    current_admin: Admin | RedirectResponse = Depends(get_current_admin_or_redirect),
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse | RedirectResponse:
    """Отображает подробную карточку заявки."""
    if isinstance(current_admin, RedirectResponse):
        return current_admin

    app = await get_application_by_id(application_id)
    if app is None:
        return RedirectResponse(
            url="/admin/applications", status_code=status.HTTP_302_FOUND
        )

    csrf_token = generate_csrf_token()
    template_response = templates.TemplateResponse(
        request=request,
        name="application_detail.html",
        context={
            "request": request,
            "brand_name": settings.BRAND_NAME,
            "admin_username": current_admin.username,
            "app": app,
            "status_labels": STATUS_LABELS,
            "statuses_for_select": STATUSES_FOR_SELECT,
            "csrf_token": csrf_token,
        },
    )
    set_csrf_cookie(template_response, csrf_token)
    return template_response


@router.post("/applications/{application_id}/status", response_model=None)
async def change_status(
    request: Request,
    application_id: int,
    new_status: str = Form(...),
    csrf_token: str = Form(alias="csrf_token"),
    current_admin: Admin = Depends(get_current_admin),
    session_token: str | None = Cookie(default=None, alias="wa_session"),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Изменяет статус заявки с проверкой CSRF из тела формы."""

    # Проверка сессии
    if not session_token:
        return RedirectResponse(
            url="/auth/login", status_code=status.HTTP_302_FOUND
        )

    from app.admin.auth import decode_session_token

    payload = decode_session_token(session_token)
    if payload is None:
        return RedirectResponse(
            url="/auth/login", status_code=status.HTTP_302_FOUND
        )

    # CSRF-проверка: токен из формы против актуального токена из cookie wa_csrf
    if not csrf_cookie or not validate_csrf(csrf_cookie, csrf_token):
        return RedirectResponse(
            url=f"/admin/applications/{application_id}",
            status_code=status.HTTP_302_FOUND,
        )

    app = await update_application_status(application_id, new_status)
    if app is None:
        return RedirectResponse(
            url="/admin/applications", status_code=status.HTTP_302_FOUND
        )
    return RedirectResponse(
        url=f"/admin/applications/{application_id}",
        status_code=status.HTTP_302_FOUND,
    )
