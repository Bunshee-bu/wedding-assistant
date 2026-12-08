"""Роутер управления заявками: список, экспорт CSV, детали, изменение статуса."""

import csv
import io
from datetime import date

from fastapi import APIRouter, Cookie, Depends, Form, Query, Request, Response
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
    list_applications_for_export,
    update_application_status,
)
from app.admin.statuses import STATUS_LABELS
from app.bot.utils.formatting import (
    format_budget,
    format_phone_ru,
    format_status_ru,
)
from app.config import settings
from app.database import get_db
from app.models.admin import Admin
from app.models.application import ApplicationStatus
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()

# Статусы, доступные для выбора в форме изменения
STATUSES_FOR_SELECT = [
    (ApplicationStatus.NEW, STATUS_LABELS[ApplicationStatus.NEW]),
    (ApplicationStatus.IN_PROGRESS, STATUS_LABELS[ApplicationStatus.IN_PROGRESS]),
    (ApplicationStatus.CONFIRMED, STATUS_LABELS[ApplicationStatus.CONFIRMED]),
    (ApplicationStatus.COMPLETED, STATUS_LABELS[ApplicationStatus.COMPLETED]),
    (ApplicationStatus.CANCELLED, STATUS_LABELS[ApplicationStatus.CANCELLED]),
]

# Заголовки CSV-файла на русском языке
CSV_HEADERS = [
    "№ заявки",
    "Молодожёны",
    "Дата свадьбы",
    "Город",
    "Количество гостей",
    "Бюджет",
    "Стиль свадьбы",
    "Телефон",
    "Электронная почта",
    "Пожелания",
    "Статус",
    "Дата поступления",
]

# Символы, с которых могут начинаться опасные формулы в электронных таблицах
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def _sanitize_csv_value(value: object) -> str:
    """Безопасно преобразует значение для записи в CSV.

    Пустые значения (None и пустая строка) превращаются в пустую ячейку.
    Значения, начинающиеся с символов формул, получают апостроф в начале,
    чтобы Excel и LibreOffice не интерпретировали их как формулы.
    """
    if value is None:
        return ""
    text = str(value)
    if text.startswith(CSV_FORMULA_PREFIXES):
        return "'" + text
    return text


def _application_to_csv_row(app) -> list[str]:
    """Формирует строку CSV с русскоязычными и человекочитаемыми данными."""
    names = " и ".join(part for part in (app.bride_name, app.groom_name) if part)
    return [
        _sanitize_csv_value(app.id),
        _sanitize_csv_value(names),
        _sanitize_csv_value(
            app.wedding_date.strftime("%d.%m.%Y") if app.wedding_date else ""
        ),
        _sanitize_csv_value(app.city),
        _sanitize_csv_value(
            app.guest_count if app.guest_count is not None else ""
        ),
        _sanitize_csv_value(
            format_budget(app.budget) if app.budget is not None else ""
        ),
        _sanitize_csv_value(app.style),
        _sanitize_csv_value(format_phone_ru(app.phone) if app.phone else ""),
        _sanitize_csv_value(app.email),
        _sanitize_csv_value(app.additional_wishes),
        _sanitize_csv_value(format_status_ru(app.status)),
        _sanitize_csv_value(
            app.created_at.strftime("%d.%m.%Y %H:%M") if app.created_at else ""
        ),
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


# Маршрут экспорта объявлен до динамического /applications/{application_id},
# иначе FastAPI попытается обработать слово "export" как ID заявки.
@router.get("/applications/export", response_class=Response, response_model=None)
async def export_applications_csv(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    sort_by: str = "created_at",
    sort_order: str = "desc",
    current_admin: Admin | RedirectResponse = Depends(get_current_admin_or_redirect),
) -> Response | RedirectResponse:
    """Экспортирует все подходящие заявки в CSV-файл.

    Учитывает текущие параметры поиска, фильтрации и сортировки,
    но не применяет пагинацию. Доступен только авторизованному
    администратору: при отсутствии сессии выполняется редирект на вход.
    """
    if isinstance(current_admin, RedirectResponse):
        return current_admin

    applications = await list_applications_for_export(
        search=search,
        status=status_filter,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    # StringIO с newline="" корректно формирует строки CSV на любой платформе
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    writer.writerow(CSV_HEADERS)
    for app in applications:
        writer.writerow(_application_to_csv_row(app))

    # BOM в начале файла помогает Excel определить кодировку UTF-8
    content = ("\ufeff" + output.getvalue()).encode("utf-8")
    filename = f"applications_{date.today().isoformat()}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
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
