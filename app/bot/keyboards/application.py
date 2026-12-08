"""Клавиатуры для анкеты заявки."""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# Варианты стилей свадьбы
WEDDING_STYLES = [
    "Классическая",
    "Современная",
    "Минимализм",
    "Романтическая",
    "Русская народная",
    "Тематическая",
    "Пока не определились",
    "Свой вариант",
]


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Главное меню Telegram-бота."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💍 Организовать свадьбу")],
            [KeyboardButton(text="✨ О нас"), KeyboardButton(text="📋 Мои заявки")],
            [KeyboardButton(text="📞 Связаться с организатором")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def get_style_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с вариантами стилей свадьбы."""
    rows = []
    # Два стиля в строке
    for i in range(0, len(WEDDING_STYLES), 2):
        row = [KeyboardButton(text=WEDDING_STYLES[i])]
        if i + 1 < len(WEDDING_STYLES):
            row.append(KeyboardButton(text=WEDDING_STYLES[i + 1]))
        rows.append(row)
    rows.append([KeyboardButton(text="◀️ Назад"), KeyboardButton(text="❌ Отмена")])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        one_time_keyboard=False,
    )


def get_contact_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура для ввода контактных данных."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="◀️ Назад"), KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )
