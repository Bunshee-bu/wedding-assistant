"""Модуль авторизации веб-панели администратора.

Обеспечивает:
- безопасное хеширование паролей через pwdlib[argon2];
- создание и проверку JWT-сессий (HttpOnly, SameSite cookie);
- генерацию и валидацию CSRF-токенов;
- проверку учётных данных администратора из конфигурации (.env).
"""

import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

# Контекст хеширования паролей (Argon2 через рекомендуемую конфигурацию pwdlib).
pwd_context = PasswordHash.recommended()

# Срок жизни сессии (24 часа).
SESSION_TTL_HOURS = 24

# Имя cookie с сессионным JWT.
SESSION_COOKIE_NAME = "wa_session"

# Имя cookie с CSRF-токеном.
CSRF_COOKIE_NAME = "wa_csrf"


def hash_password(password: str) -> str:
    """Хеширует пароль с использованием Argon2.

    Args:
        password: Открытый пароль.

    Returns:
        Строка хеша для хранения в базе данных.
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет пароль против хеша.

    Args:
        plain_password: Открытый пароль для проверки.
        hashed_password: Хеш из базы данных.

    Returns:
        True, если пароль совпадает, иначе False.
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def verify_admin_credentials(username: str, password: str) -> bool:
    """Проверяет учётные данные администратора из конфигурации.

    Сравнивает переданные логин и пароль со значениями из .env.
    Пароль из .env сравнивается напрямую (он задаётся администратором
    при развёртывании, а не хранится в БД в виде хеша).

    Args:
        username: Имя пользователя.
        password: Пароль.

    Returns:
        True, если учётные данные верны.
    """
    if username != settings.ADMIN_USERNAME:
        return False
    return secrets.compare_digest(password, settings.ADMIN_PASSWORD)


def create_session_token(username: str) -> str:
    """Создаёт подписанный JWT-токен сессии.

    Токен содержит имя пользователя, время выпуска, срок жизни
    и CSRF-токен для защиты от подделки межсайтовых запросов.

    Args:
        username: Имя пользователя.

    Returns:
        Закодированный JWT-строка.
    """
    csrf_token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=SESSION_TTL_HOURS)
    payload = {
        "sub": username,
        "csrf": csrf_token,
        "iat": now,
        "exp": exp,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def decode_session_token(token: str) -> dict | None:
    """Декодирует и проверяет JWT-токен сессии.

    Args:
        token: JWT-строка.

    Returns:
        Словет с полезной нагрузкой или None, если токен недействителен.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def generate_csrf_token() -> str:
    """Генерирует случайный CSRF-токен."""
    return secrets.token_urlsafe(32)


def set_session_cookie(response, token: str) -> None:
    """УстанавливаетHttpOnly, SameSession cookie с токеном сессии.

    Cookie недоступна для JavaScript (HttpOnly), передаётся только
    при одностороннем запросе (SameSite=lax), имеет ограниченный срок жизни.

    Args:
        response: Объект ответа FastAPI/Starlette.
        token: JWT-токен сессии.
    """
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # True при использовании HTTPS в продакшене
        max_age=SESSION_TTL_HOURS * 3600,
        path="/",
    )


def set_csrf_cookie(response, csrf_token: str) -> None:
    """Устанавливает cookie с CSRF-токеном (не HttpOnly, чтобы JS мог читать).

    Args:
        response: Объект ответа FastAPI/Starlette.
        csrf_token: CSRF-токен.
    """
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        samesite="lax",
        secure=False,
        max_age=SESSION_TTL_HOURS * 3600,
        path="/",
    )


def clear_session_cookies(response) -> None:
    """Удаляет cookie сессии и CSRF при выходе."""
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")


def validate_csrf(session_csrf: str | None, request_csrf: str | None) -> bool:
    """Сравнивает CSRF-токен из сессии и из запроса.

    Используется constantes-time сравнение для защиты от timing-атак.

    Args:
        session_csrf: CSRF-токен из payload JWT-сессии.
        request_csrf: CSRF-токен из заголовка X-CSRF-Token или cookie.

    Returns:
        True, если токены совпадают.
    """
    if not session_csrf or not request_csrf:
        return False
    return secrets.compare_digest(session_csrf, request_csrf)
