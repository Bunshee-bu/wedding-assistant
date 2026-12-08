"""Роутер авторизации: вход, выход, проверка сессии."""

from fastapi import APIRouter, Cookie, Form, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette import status

from app.admin import templates
from app.admin.auth import (
    CSRF_COOKIE_NAME,
    clear_session_cookies,
    create_session_token,
    generate_csrf_token,
    set_csrf_cookie,
    set_session_cookie,
    validate_csrf,
    verify_admin_credentials,
)
from app.config import settings

router = APIRouter()


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    """Отображает страницу входа администратора."""
    csrf_token = generate_csrf_token()
    response = templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "request": request,
            "brand_name": settings.BRAND_NAME,
            "csrf_token": csrf_token,
        },
    )
    set_csrf_cookie(response, csrf_token)
    return response


@router.post("/login", response_model=None)
async def login(
    request: Request,
    response: Response,
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
) -> HTMLResponse | RedirectResponse:
    """Обрабатывает вход администратора.

    Проверяет CSRF-токен из скрытого поля формы против значения в cookie,
    проверяет учётные данные, создаёт сессию и перенаправляет на дашборд.
    """
    # CSRF-проверка: токен из формы должен совпадать с токеном из cookie
    if not validate_csrf(csrf_token, csrf_cookie):
        response = templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "request": request,
                "brand_name": settings.BRAND_NAME,
                "error": "CSRF-проверка не пройдена. Попробуйте снова.",
                "csrf_token": generate_csrf_token(),
            },
            status_code=status.HTTP_403_FORBIDDEN,
        )
        return response

    if not verify_admin_credentials(username, password):
        new_csrf = generate_csrf_token()
        response = templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "request": request,
                "brand_name": settings.BRAND_NAME,
                "error": "Неверное имя пользователя или пароль",
                "csrf_token": new_csrf,
            },
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
        set_csrf_cookie(response, new_csrf)
        return response

    token = create_session_token(username)
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    set_session_cookie(response, token)
    # Обновляем CSRF cookie для новой сессии
    new_csrf = generate_csrf_token()
    set_csrf_cookie(response, new_csrf)
    return response


@router.post("/logout")
async def logout(
    response: Response,
) -> RedirectResponse:
    """Выход из системы — удаляет cookie сессии."""
    response = RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)
    clear_session_cookies(response)
    return response
