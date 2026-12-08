"""Бизнес-логика Telegram-бота: работа с заявками и уведомлениями.

Содержит функции для сохранения заявок в базу данных, получения
списка заявок пользователя, получения деталей заявки с проверкой
принадлежности и отправки уведомлений администратору.
"""

import logging
from decimal import Decimal
from datetime import date

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.application import Application, ApplicationStatus
from app.config import settings
from app.bot.utils.validators import split_names

logger = logging.getLogger(__name__)


async def save_application(data: dict, telegram_user_id: int, telegram_username: str | None) -> int:
    """Сохраняет заполненную анкету в таблицу applications.

    Args:
        data: Данные анкеты из FSM (names, wedding_date, city, guest_count, budget, style, phone, email, additional_wishes).
        telegram_user_id: ID пользователя в Telegram.
        telegram_username: Имя пользователя в Telegram (без @).

    Returns:
        ID созданной заявки.

    Raises:
        Exception: при ошибке записи в базу данных.
    """
    async with async_session() as session:
        # Корректно разбиваем имена на невесту и жениха по разделителю «и»
        names = data.get("names", "").strip()
        bride_name, groom_name = split_names(names)

        application = Application(
            telegram_user_id=telegram_user_id,
            telegram_username=telegram_username,
            bride_name=bride_name,
            groom_name=groom_name,
            wedding_date=data.get("wedding_date"),
            city=data.get("city"),
            guest_count=data.get("guest_count"),
            budget=data.get("budget"),
            style=data.get("style"),
            phone=data.get("phone"),
            email=data.get("email") or None,
            additional_wishes=data.get("additional_wishes") or None,
            status=ApplicationStatus.NEW,
        )
        session.add(application)
        await session.commit()
        await session.refresh(application)
        logger.info(
            "Заявка №%d сохранена для пользователя %s (невеста: %s, жених: %s)",
            application.id,
            telegram_user_id,
            bride_name,
            groom_name,
        )
        return application.id


async def get_user_applications(telegram_user_id: int) -> list[dict]:
    """Возвращает список заявок пользователя из базы данных.

    Args:
        telegram_user_id: ID пользователя в Telegram.

    Returns:
        Список словарей с данными заявок (id, wedding_date, status).
    """
    async with async_session() as session:
        result = await session.execute(
            select(Application)
            .where(Application.telegram_user_id == telegram_user_id)
            .order_by(Application.created_at.desc())
        )
        applications = result.scalars().all()
        return [
            {
                "id": app.id,
                "wedding_date": app.wedding_date,
                "status": app.status,
                "created_at": app.created_at,
            }
            for app in applications
        ]


async def get_application_by_id(application_id: int) -> dict | None:
    """Возвращает подробную информацию о заявке по её ID.

    Args:
        application_id: ID заявки.

    Returns:
        Словарь с данными заявки или None, если заявка не найдена.
    """
    async with async_session() as session:
        result = await session.execute(
            select(Application).where(Application.id == application_id)
        )
        app = result.scalar_one_or_none()
        if app is None:
            return None
        return {
            "id": app.id,
            "telegram_user_id": app.telegram_user_id,
            "telegram_username": app.telegram_username,
            "bride_name": app.bride_name,
            "groom_name": app.groom_name,
            "wedding_date": app.wedding_date,
            "city": app.city,
            "guest_count": app.guest_count,
            "budget": app.budget,
            "style": app.style,
            "phone": app.phone,
            "email": app.email,
            "additional_wishes": app.additional_wishes,
            "status": app.status,
            "created_at": app.created_at,
        }


async def get_application_by_id_for_user(
    application_id: int, telegram_user_id: int
) -> dict | None:
    """Возвращает подробную информацию о заявке с проверкой принадлежности пользователю.

    Args:
        application_id: ID заявки.
        telegram_user_id: ID пользователя в Telegram.

    Returns:
        Словарь с данными заявки или None, если заявка не найдена
        или не принадлежит указанному пользователю.
    """
    async with async_session() as session:
        result = await session.execute(
            select(Application).where(
                Application.id == application_id,
                Application.telegram_user_id == telegram_user_id,
            )
        )
        app = result.scalar_one_or_none()
        if app is None:
            return None
        return {
            "id": app.id,
            "telegram_user_id": app.telegram_user_id,
            "telegram_username": app.telegram_username,
            "bride_name": app.bride_name,
            "groom_name": app.groom_name,
            "wedding_date": app.wedding_date,
            "city": app.city,
            "guest_count": app.guest_count,
            "budget": app.budget,
            "style": app.style,
            "phone": app.phone,
            "email": app.email,
            "additional_wishes": app.additional_wishes,
            "status": app.status,
            "created_at": app.created_at,
        }


async def notify_admin(bot: Bot, application_id: int, data: dict) -> None:
    """Отправляет уведомление администратору о новой заявке.

    Если уведомление не удалось отправить, заявка остаётся в базе данных.
    Ошибка записывается в журнал без раскрытия секретных данных.

    Args:
        bot: Экземпляр бота aiogram.
        application_id: ID созданной заявки.
        data: Данные анкеты для формирования уведомления.
    """
    admin_id = settings.ADMIN_TELEGRAM_ID
    if admin_id is None:
        logger.warning(
            "ADMIN_TELEGRAM_ID не задан, уведомление о заявке №%d не отправлено",
            application_id,
        )
        return

    from app.bot.utils.formatting import format_admin_notification
    from app.config import settings as _settings

    message = format_admin_notification(
        application_id=application_id,
        data=data,
        brand_name=_settings.BRAND_NAME,
    )

    try:
        await bot.send_message(
            chat_id=admin_id,
            text=message,
            parse_mode="HTML",
        )
        logger.info(
            "Уведомление о заявке №%d успешно отправлено администратору (ID: %s)",
            application_id,
            admin_id,
        )
    except Exception as exc:
        logger.error(
            "Не удалось отправить уведомление администратору о заявке №%d: %s",
            application_id,
            type(exc).__name__,
        )
