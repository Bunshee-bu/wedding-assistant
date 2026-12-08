"""Пакет сервисов бота."""

from app.bot.services.application import (
    save_application,
    get_user_applications,
    get_application_by_id,
    get_application_by_id_for_user,
    notify_admin,
)

__all__ = [
    "save_application",
    "get_user_applications",
    "get_application_by_id",
    "get_application_by_id_for_user",
    "notify_admin",
]
