"""Общие клавиатуры бота: кнопки «Назад», «Отмена», «Пропустить».

Используются на нескольких этапах заполнения анкеты.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def get_back_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопками «Назад» и «Отмена»."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def get_skip_back_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопками «Пропустить», «Назад», «Отмена»."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⏭️ Пропустить")],
            [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def get_confirm_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с кнопками «Подтвердить», «Изменить», «Отмена»."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Подтвердить заявку")],
            [KeyboardButton(text="✏️ Изменить данные"), KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )
