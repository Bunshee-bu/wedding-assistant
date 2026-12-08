"""Пакет клавиатур бота."""

from app.bot.keyboards.common import (
    get_back_cancel_keyboard,
    get_skip_back_cancel_keyboard,
    get_confirm_cancel_keyboard,
)
from app.bot.keyboards.application import (
    get_main_menu_keyboard,
    get_style_keyboard,
    get_contact_keyboard,
    WEDDING_STYLES,
)
from app.bot.keyboards.inline import (
    get_applications_list_keyboard,
    get_application_detail_keyboard,
)

__all__ = [
    "get_back_cancel_keyboard",
    "get_skip_back_cancel_keyboard",
    "get_confirm_cancel_keyboard",
    "get_main_menu_keyboard",
    "get_style_keyboard",
    "get_contact_keyboard",
    "get_applications_list_keyboard",
    "get_application_detail_keyboard",
    "WEDDING_STYLES",
]
