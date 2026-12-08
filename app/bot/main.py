"""Точка входа Telegram-бота Wedding Assistant.

Настраивает диспетчер aiogram, регистрирует все роутеры хендеров
и запускает polling. Предназначен для запуска командой:

    python -m app.bot.main
"""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.config import settings
from app.bot.handlers.start import router as start_router
from app.bot.handlers.application import router as application_router

logger = logging.getLogger(__name__)


async def on_startup() -> None:
    """Действия при запуске бота.

    Выполняет инициализацию базы данных через SQLAlchemy create_all.
    """
    from app.database import init_db

    await init_db()
    logger.info("База данных инициализирована при запуске бота")


async def on_shutdown() -> None:
    """Действия при остановке бота — корректное завершение сессии."""
    logger.info("Бот остановлен")


async def main() -> None:
    """Запуск Telegram-бота в режиме polling."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher()

    # Регистрация роутеров хендеров (включая callback-запросы)
    dp.include_router(start_router)
    dp.include_router(application_router)

    await on_startup()

    try:
        await dp.start_polling(bot)
    finally:
        await on_shutdown()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
