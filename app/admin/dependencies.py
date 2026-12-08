"""Зависимости для веб-панели администратора.

Обеспечивает:
- получение асинхронной сессии SQLAlchemy;
- получение текущего авторизованного администратора из JWT- cookie;
- проверку CSRF-токена для изменяющих запросов.
"""

from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from fastapi.responses import RedirectResponse

from app.admin.auth import (
    CSRF_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    decode_session_token,
    validate_csrf,
)
from app.database import async_session
from app.models.admin import Admin
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def get_db() -> AsyncSession:
    """Зависимость для получения асинхронной сессии БД."""
    async with async_session() as session:
        yield session


async def get_current_admin(
    request: Request,
    db: AsyncSession = Depends(get_db),
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Admin:
    """Возвращает текущего авторизованного администратора.

    Проверяет JWT-токен в cookie и загружает администратора из БД.
    Если токен отсутствует или недействителен — выбрасывает 401.

    Args:
        request: Объект запроса FastAPI.
        db: Сессия БД.
        session_token: Токен сессии из cookie.

    Returns:
        Объект администратора.

    Raises:
        HTTPException: 401, если не авторизован.
    """
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Требуется авторизация",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_session_token(session_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Недействительный или истёкший сеанс",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Некорректный сеанс",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await db.execute(select(Admin).where(Admin.username == username))
    admin = result.scalar_one_or_none()
    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Администратор не найден или деактивирован",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return admin


async def verify_csrf(
    request: Request,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE_NAME),
    csrf_header: str | None = Header(default=None),
) -> None:
    """Проверяет CSRF-токен для изменяющих запросов.

    Сравнивает CSRF-токен из payload сессии с токеном из заголовка
    X-CSRF-Token или cookie. Заголовок имеет приоритет.

    Args:
        request: Объект запроса.
        session_token: Токен сессии.
        csrf_cookie: CSRF-токен из cookie.
        csrf_header: CSRF-токен из заголовка X-CSRF-Token.

    Raises:
        HTTPException: 403, если CSRF-проверка не пройдена.
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Отсутствует сессия",
        )

    payload = decode_session_token(session_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недействительная сессия",
        )

    session_csrf = payload.get("csrf")
    request_csrf = csrf_header or csrf_cookie

    if not validate_csrf(session_csrf, request_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF-проверка не пройдена",
        )


CurrentAdmin = Annotated[Admin, Depends(get_current_admin)]
