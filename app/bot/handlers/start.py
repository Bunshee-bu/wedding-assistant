"""Хендеры команды /start и главного меню Telegram-бота.

Обрабатывают:
- команду /start — приветствие и главное меню;
- кнопки главного меню: «Организовать свадьбу», «О нас»,
  «Мои заявки», «Связаться с organisтором»;
- callback-запросы для просмотра деталей заявок и навигации.
"""

from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.config import settings
from app.bot.keyboards import (
    get_main_menu_keyboard,
    get_applications_list_keyboard,
    get_application_detail_keyboard,
)
from app.bot.states.application import ApplicationForm
from app.bot.services.application import get_user_applications, get_application_by_id_for_user
from app.bot.utils.formatting import (
    format_application_list,
    format_application_detail,
)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Обработчик команды /start.

    Сбрасывает любое активное состояние FSM, приветствует пользователя
    и показывает главное меню.
    """
    await state.clear()
    welcome_text = (
        f"Добро пожаловать в <b>{settings.BRAND_NAME}</b>!\n\n"
        "Я помогу вам оставить заявку на организацию свадьбы.\n"
        "Выберите действие в меню ниже:"
    )
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    """Обработчик команды /menu — показывает главное меню."""
    await state.clear()
    await message.answer(
        "Главное меню:",
        reply_markup=get_main_menu_keyboard(),
    )


@router.message(F.text == "💍 Организовать свадьбу")
async def btn_start_application(message: Message, state: FSMContext) -> None:
    """Начинает заполнение анкеты свадебной заявки.

    Сбрасывает предыдущее состояние FSM и переходит к первому шагу —
    вводу имён молодожёнов.
    """
    await state.clear()
    await state.set_state(ApplicationForm.names)
    await message.answer(
        "Давайте составим заявку на организацию вашей свадьбы.\n\n"
        "Шаг 1 из 9.\n"
        "Введите имена молодожёнов (например, «Анастасия и Дмитрий»):",
        reply_markup=None,
    )


@router.message(F.text == "✨ О нас")
async def btn_about(message: Message) -> None:
    """Показывает информацию о компании-организаторе."""
    about_text = (
        f"<b>{settings.BRAND_NAME}</b>\n\n"
        f"Над вашим праздником работает {settings.ORGANIZER_NAME}.\n\n"
        "Мы поможем сделать ваш свадебный день незабываемым: от подбора "
        "локации и декора до координации в день торжества.\n\n"
        "Оставьте заявку, и мы свяжемся с вами для обсуждения деталей."
    )
    contact_lines = []
    if settings.CONTACT_PHONE:
        contact_lines.append(f"📞 {settings.CONTACT_PHONE}")
    if settings.CONTACT_EMAIL:
        contact_lines.append(f"✉️ {settings.CONTACT_EMAIL}")
    if contact_lines:
        about_text += "\n\n" + "\n".join(contact_lines)
    await message.answer(about_text)


@router.message(F.text == "📋 Мои заявки")
async def btn_my_applications(message: Message) -> None:
    """Показывает интерактивный список заявок текущего пользователя."""
    applications = await get_user_applications(message.from_user.id)
    if not applications:
        await message.answer(
            "✨ У вас пока нет заявок.\n\n"
            "Создайте первую заявку, нажав «Организовать свадьбу».",
            reply_markup=get_main_menu_keyboard(),
        )
        return

    text = format_application_list(applications)
    keyboard = get_applications_list_keyboard(applications)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith("app_detail:"))
async def cb_show_application_detail(callback: CallbackQuery) -> None:
    """Показывает подробную информацию о выбранной заявке.

    Проверяет принадлежность заявки текущему пользователю.
    """
    application_id = int(callback.data.split(":", 1)[1])
    telegram_user_id = callback.from_user.id

    app = await get_application_by_id_for_user(application_id, telegram_user_id)
    if app is None:
        await callback.answer(
            "Заявка не найдена или не относится к вам.", show_alert=True
        )
        return

    text = format_application_detail(app, brand_name=settings.BRAND_NAME)
    keyboard = get_application_detail_keyboard(application_id)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "back_to_applications")
async def cb_back_to_applications(callback: CallbackQuery) -> None:
    """Возврат к списку заявок пользователя."""
    applications = await get_user_applications(callback.from_user.id)
    if not applications:
        await callback.message.edit_text(
            "✨ У вас пока нет заявок.\n\n"
            "Создайте первую заявку, нажав «Организовать свадьбу».",
        )
        await callback.answer()
        return

    text = format_application_list(applications)
    keyboard = get_applications_list_keyboard(applications)
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "back_to_menu")
async def cb_back_to_menu(callback: CallbackQuery) -> None:
    """Возврат в главное меню.

    Редактирует текущее сообщение (убирая inline-клавиатуру) и отправляет
    новое сообщение с обычной клавиатурой главного меню, так как
    ReplyKeyboardMarkup нельзя передать в edit_text().
    """
    await callback.message.edit_text(
        "Главное меню:",
    )
    await callback.message.answer(
        "Выберите действие:",
        reply_markup=get_main_menu_keyboard(),
    )
    await callback.answer()


@router.message(F.text == "📞 Связаться с организатором")
async def btn_contact_organizer(message: Message) -> None:
    """Показывает контактные данные organisтора."""
    lines = [f"<b>{settings.ORGANIZER_NAME}</b> — организатор свадеб"]
    if settings.CONTACT_PHONE:
        lines.append(f"📞 Телефон: {settings.CONTACT_PHONE}")
    if settings.CONTACT_EMAIL:
        lines.append(f"✉️ Email: {settings.CONTACT_EMAIL}")
    lines.append("")
    lines.append("Напишите нам, и мы с радостью ответим на ваши вопросы.")
    await message.answer("\n".join(lines))
