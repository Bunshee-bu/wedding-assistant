"""Точка входа веб-панели администратора Wedding Assistant.

Создаёт FastAPI-приложение, подключает роутеры, настраивает шаблоны
и статические файлы. Запуск независимо от Telegram-бота:

    python -m app.admin.main
"""

import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette import status

from app.admin import templates
from app.admin.auth import decode_session_token
from app.admin.routers import analytics, applications, auth, dashboard
from app.bot.utils.formatting import format_budget
from app.config import settings

logger = logging.getLogger(__name__)

app = FastAPI(
    title=f"{settings.BRAND_NAME} — Панель администратора",
    description="Информационная система для управления заявками на организацию свадеб",
    version="1.0.0",
)

# Подключение статических файлов
app.mount(
    "/static",
    StaticFiles(directory="app/admin/static"),
    name="static",
)

# Настройка шаблонов и пользовательских фильтров (экземпляр templates из app.admin.__init__)
templates.env.filters["format_budget"] = format_budget

# Подключение роутеров
app.include_router(auth.router, prefix="/auth")
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(applications.router, prefix="/admin")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения (замена @app.on_event)."""
    from app.database import init_db

    await init_db()
    logger.info("Веб-панель администратора запущена")
    yield
    logger.info("Веб-панель администратора остановлена")


app.router.lifespan_context = lifespan


@app.get("/health", include_in_schema=False)
async def health() -> dict[str, str]:
    """Проверка работоспособности для Docker healthcheck.

    Возвращает только общий статус сервиса и не раскрывает
    конфигурацию, секреты или данные клиентов.
    """
    return {"status": "ok"}


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> RedirectResponse:
    """Отдаёт favicon в цвете бургунди."""
    return RedirectResponse(url="/static/favicon.svg", status_code=status.HTTP_302_FOUND)


@app.get("/", include_in_schema=False)
async def root(request: Request) -> RedirectResponse:
    """Перенаправляет на дашборд или страницу входа."""
    session_token = request.cookies.get("wa_session")
    if session_token:
        payload = decode_session_token(session_token)
        if payload is not None:
            return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    return RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)


def main() -> None:
    """Точка входа для запуска веб-панели администратора."""
    uvicorn.run(
        "app.admin.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()
