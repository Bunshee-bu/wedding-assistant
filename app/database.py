"""Подключение к базе данных SQLite через SQLAlchemy.

Обеспечивает:
- асинхронный движок на базе aiosqlite;
- режим WAL для параллельного чтения/записи из бота и админ-панели;
- busy_timeout для ожидания освобождения БД при блокировке;
- создание таблиц через SQLAlchemy create_all;
- корректное закрытие движка после самостоятельной инициализации.
"""

import asyncio
import logging
from typing import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.db.base import Base

# Импортируем все модели, чтобы они зарегистрировались в метаданных Base
# перед вызовом create_all. Иначе таблицы не будут созданы.
from app.models.admin import Admin  # noqa: F401
from app.models.application import Application  # noqa: F401

from app.admin.auth import hash_password

logger = logging.getLogger(__name__)

# Движок SQLAlchemy для SQLite (async через aiosqlite).
# check_same_thread=False позволяет использовать соединение из разных потоков.
# connect_args передают параметры SQLite: busy_timeout (мс) и WAL-режим.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args={
        "check_same_thread": False,
    },
)

# Фабрика асинхронных сессий.
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record) -> None:
    """Включает WAL-режим и busy_timeout при каждом подключении к SQLite.

    WAL позволяет читателям и писателям работать параллельно (бот и админ-панель),
    busy_timeout устанавливает время ожидания освобождения БД при блокировке.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Зависимость для получения асинхронной сессии БД.

    Используется в FastAPI (Depends) и в хендлерах бота.
    Гарантирует закрытие сессии после использования.
    """
    async with async_session() as session:
        yield session


async def init_db() -> None:
    """Инициализация базы данных: создание всех таблиц через create_all.

    Вызывается при старте приложения. Создаёт таблицы applications и admins,
    если они ещё не существуют. После создания таблиц движок закрывается,
    чтобы не держать соединение открытым при автономном запуске модуля.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Автоматически создаём администратора из настроек окружения,
    # если запись ещё не существует.
    async with async_session() as session:
        from sqlalchemy import select

        result = await session.execute(select(Admin).where(Admin.username == settings.ADMIN_USERNAME))
        admin = result.scalar_one_or_none()
        if admin is None:
            session.add(
                Admin(
                    username=settings.ADMIN_USERNAME,
                    hashed_password=hash_password(settings.ADMIN_PASSWORD),
                    is_active=True,
                )
            )
            await session.commit()
            logger.info("Администратор создан из настроек окружения")

    logger.info("База данных инициализирована: таблицы созданы через create_all")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
