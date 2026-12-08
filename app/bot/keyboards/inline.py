"""Интерактивные inline-клавиатуры бота.

Используются для списка заявок, просмотра деталей и навигации
между экранами без загромождения основного меню.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_applications_list_keyboard(applications: list[dict]) -> InlineKeyboardMarkup:
    """Клавиатура со списком заявок пользователя.

    Каждая заявка — отдельная кнопка с ID в callback-данных.
    """
    buttons = []
    for app in applications:
        app_id = app.get("id")
        date_str = app.get("wedding_date")
        if date_str:
            date_label = date_str.strftime("%d.%m.%Y")
        else:
            date_label = "—"
        status_short = {
            "new": "новая",
            "confirmed": "подтверждена",
            "in_progress": "в работе",
            "completed": "завершена",
            "cancelled": "отменена",
        }.get(app.get("status", "new"), "новая")

        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"Заявка №{app_id} — {date_label} ({status_short})",
                    callback_data=f"app_detail:{app_id}",
                )
            ]
        )

    buttons.append(
        [InlineKeyboardButton(text="◀️ В главное меню", callback_data="back_to_menu")]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_application_detail_keyboard(application_id: int) -> InlineKeyboardMarkup:
    """Клавиатура для экрана деталей заявки.

    Кнопки: «Назад к списку заявок», «В главное меню».
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="◀️ К списку заявок",
                    callback_data="back_to_applications",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏠 В главное меню",
                    callback_data="back_to_menu",
                )
            ],
        ]
    )
