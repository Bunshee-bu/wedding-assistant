"""Хендеры пошаговой анкеты свадебной заявки (FSM).

Обрабатывают все шаги заполнения анкеты с валидацией,
поддержкой кнопок «Назад», «Отмена», «Пропустить» и предпросмотром.
"""

import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State

from app.bot.states.application import ApplicationForm
from app.bot.keyboards import (
    get_style_keyboard,
    get_back_cancel_keyboard,
    get_skip_back_cancel_keyboard,
    get_confirm_cancel_keyboard,
    WEDDING_STYLES,
)
from app.bot.utils.validators import (
    ValidationError,
    validate_names,
    validate_wedding_date,
    validate_city,
    validate_guest_count,
    validate_budget,
    validate_style,
    validate_phone,
    validate_email,
    validate_additional_wishes,
)
from app.bot.utils.formatting import format_application_preview
from app.bot.services.application import save_application, notify_admin
from app.config import settings

logger = logging.getLogger(__name__)

router = Router()

# Состояния, для которых доступна кнопка «Пропустить»
SKIPPABLE_STATES = {ApplicationForm.contact_email, ApplicationForm.additional_wishes}

# Порядок состояний для навигации «На назад»
STATE_ORDER = [
    ApplicationForm.names,
    ApplicationForm.wedding_date,
    ApplicationForm.city,
    ApplicationForm.guest_count,
    ApplicationForm.budget,
    ApplicationForm.style,
    ApplicationForm.contact_phone,
    ApplicationForm.contact_email,
    ApplicationForm.additional_wishes,
    ApplicationForm.preview,
]

# Тексты вопросов для каждого состояния
STATE_QUESTIONS = {
    ApplicationForm.names: (
        "Шаг 1 из 9.\n"
        "Введите имена молодожёнов (например, «Анастасия и Дмитрий»):"
    ),
    ApplicationForm.wedding_date: (
        "Шаг 2 из 9.\n"
        "Введите предполагаемую дату свадьбы в формате ДД.ММ.ГГГГ "
        "(например, 15.06.2025):"
    ),
    ApplicationForm.city: (
        "Шаг 3 из 9.\n"
        "Введите город или место проведения свадьбы:"
    ),
    ApplicationForm.guest_count: (
        "Шаг 4 из 9.\n"
        "Введите планируемое количество гостей (целое число):"
    ),
    ApplicationForm.budget: (
        "Шаг 5 из 9.\n"
        "Введите планируемый бюджет (например, 850 000):"
    ),
    ApplicationForm.style: (
        "Шаг 6 из 9.\n"
        "Выберите желаемый стиль свадьбы:"
    ),
    ApplicationForm.contact_phone: (
        "Шаг 7 из 9.\n"
        "Введите ваш контактный телефон:"
    ),
    ApplicationForm.contact_email: (
        "Шаг 8 из 9.\n"
        "Введите ваш email (опционально, нажмите «Пропустить», если не нужно):"
    ),
    ApplicationForm.additional_wishes: (
        "Шаг 9 из 9.\n"
        "Введите дополнительные пожелания (опционально, нажмите «Пропустить», если нет):"
    ),
}

# Соответствие состояния ключу в данных FSM
STATE_DATA_KEYS = {
    ApplicationForm.names: "names",
    ApplicationForm.wedding_date: "wedding_date",
    ApplicationForm.city: "city",
    ApplicationForm.guest_count: "guest_count",
    ApplicationForm.budget: "budget",
    ApplicationForm.style: "style",
    ApplicationForm.contact_phone: "phone",
    ApplicationForm.contact_email: "email",
    ApplicationForm.additional_wishes: "additional_wishes",
}


def _get_history(state_data: dict) -> list[str]:
    """Возвращает историю посещённых состояний из данных FSM."""
    return state_data.get("_history", [])


def _push_history(state_data: dict, state_name: str) -> list[str]:
    """Добавляет состояние в историю и возвращает обновлённый список."""
    history = _get_history(state_data)
    if state_name not in history:
        history.append(state_name)
    return history


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отменяет заполнение анкеты и возвращает в главное меню."""
    await state.clear()
    await message.answer(
        "Заполнение анкеты отменено. Вы можете начать заново в любое время.",
        reply_markup=None,
    )
    from app.bot.handlers.start import get_main_menu_keyboard as _menu
    await message.answer(
        "Главное меню:",
        reply_markup=_menu(),
    )


@router.message(F.text == "❌ Отмена")
async def btn_cancel(message: Message, state: FSMContext) -> None:
    """Обработчик кнопки «Отмена» в любом состоянии анкеты."""
    await state.clear()
    await message.answer(
        "Заполнение анкеты отменено.",
        reply_markup=None,
    )
    from app.bot.handlers.start import get_main_menu_keyboard as _menu
    await message.answer(
        "Главное меню:",
        reply_markup=_menu(),
    )


@router.message(F.text == "◀️ Назад")
async def btn_back(message: Message, state: FSMContext) -> None:
    """Обработчик кнопки «Назад» — возвращает к предыдущему вопросу."""
    current_state = await state.get_state()
    if current_state is None:
        await message.answer(
            "Вы не заполняете анкету.",
            reply_markup=None,
        )
        return

    data = await state.get_data()
    history = _get_history(data)

    current_state_str = current_state.split(":")[-1] if ":" in current_state else current_state
    try:
        current_idx = STATE_ORDER.index(
            ApplicationForm.__members__[current_state_str]
        )
    except (ValueError, KeyError, AttributeError):
        await state.clear()
        await message.answer(
            "Не удалось определить предыдущий шаг.",
            reply_markup=None,
        )
        from app.bot.handlers.start import get_main_menu_keyboard as _menu
        await message.answer(
            "Главное меню:",
            reply_markup=_menu(),
        )
        return

    if current_idx == 0:
        await message.answer(
            "Это первый шаг. Назад недоступно.",
            reply_markup=None,
        )
        return

    previous_state = STATE_ORDER[current_idx - 1]
    await state.set_state(previous_state)

    data_key = STATE_DATA_KEYS.get(ApplicationForm.__members__[current_state_str])
    if data_key and data_key in data:
        del data[data_key]
    new_history = [s for s in history if s != current_state_str]
    await state.update_data(_history=new_history, **data)

    question = STATE_QUESTIONS.get(previous_state, "")
    keyboard = _get_keyboard_for_state(previous_state)
    await message.answer(question, reply_markup=keyboard)


def _get_keyboard_for_state(state: State):
    """Возвращает клавиатуру дляgiven состояния."""
    if state == ApplicationForm.style:
        return get_style_keyboard()
    if state in SKIPPABLE_STATES:
        return get_skip_back_cancel_keyboard()
    return get_back_cancel_keyboard()


@router.message(ApplicationForm.names)
async def process_names(message: Message, state: FSMContext) -> None:
    """Шаг 1: ввод имён молодожёнов."""
    try:
        names = validate_names(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(names=names)
    data = await state.get_data()
    history = _push_history(data, "names")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.wedding_date)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.wedding_date],
        reply_markup=get_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.wedding_date)
async def process_wedding_date(message: Message, state: FSMContext) -> None:
    """Шаг 2: ввод даты свадьбы."""
    try:
        wedding_date = validate_wedding_date(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(wedding_date=wedding_date)
    data = await state.get_data()
    history = _push_history(data, "wedding_date")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.city)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.city],
        reply_markup=get_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.city)
async def process_city(message: Message, state: FSMContext) -> None:
    """Шаг 3: ввод города/места проведения."""
    try:
        city = validate_city(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(city=city)
    data = await state.get_data()
    history = _push_history(data, "city")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.guest_count)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.guest_count],
        reply_markup=get_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.guest_count)
async def process_guest_count(message: Message, state: FSMContext) -> None:
    """Шаг 4: ввод количества гостей."""
    try:
        guest_count = validate_guest_count(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(guest_count=guest_count)
    data = await state.get_data()
    history = _push_history(data, "guest_count")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.budget)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.budget],
        reply_markup=get_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.budget)
async def process_budget(message: Message, state: FSMContext) -> None:
    """Шаг 5: ввод бюджета."""
    try:
        budget = validate_budget(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(budget=budget)
    data = await state.get_data()
    history = _push_history(data, "budget")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.style)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.style],
        reply_markup=get_style_keyboard(),
    )


@router.message(ApplicationForm.style)
async def process_style(message: Message, state: FSMContext) -> None:
    """Шаг 6: выбор стиля свадьбы."""
    text = message.text.strip()

    if text == "Свой вариант":
        await message.answer(
            "Введите свой вариант стиля свадьбы:",
            reply_markup=get_back_cancel_keyboard(),
        )
        return

    if text not in WEDDING_STYLES:
        await message.answer(
            "Пожалуйста, выберите стиль из списка или укажите «Свой вариант»."
        )
        return

    style = text if text != "Пока не определились" else "Не определились"
    await state.update_data(style=style)
    data = await state.get_data()
    history = _push_history(data, "style")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.contact_phone)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.contact_phone],
        reply_markup=get_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.contact_phone)
async def process_contact_phone(message: Message, state: FSMContext) -> None:
    """Шаг 7: ввод контактного телефона."""
    try:
        phone = validate_phone(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз:"
        )
        return

    await state.update_data(phone=phone)
    data = await state.get_data()
    history = _push_history(data, "contact_phone")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.contact_email)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.contact_email],
        reply_markup=get_skip_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.contact_email)
async def process_contact_email(message: Message, state: FSMContext) -> None:
    """Шаг 8: ввод email (опционально)."""
    if message.text == "⏭️ Пропустить":
        await state.update_data(email=None)
        data = await state.get_data()
        history = _push_history(data, "contact_email")
        await state.update_data(_history=history)

        await state.set_state(ApplicationForm.additional_wishes)
        await message.answer(
            STATE_QUESTIONS[ApplicationForm.additional_wishes],
            reply_markup=get_skip_back_cancel_keyboard(),
        )
        return

    try:
        email = validate_email(message.text)
    except ValidationError as exc:
        await message.answer(
            f"{exc.message}\n\nПопробуйте ещё раз или нажмите «Пропустить»:"
        )
        return

    await state.update_data(email=email)
    data = await state.get_data()
    history = _push_history(data, "contact_email")
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.additional_wishes)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.additional_wishes],
        reply_markup=get_skip_back_cancel_keyboard(),
    )


@router.message(ApplicationForm.additional_wishes)
async def process_additional_wishes(message: Message, state: FSMContext) -> None:
    """Шаг 9: ввод дополнительных пожеланий (опционально)."""
    if message.text == "⏭️ Пропустить":
        await state.update_data(additional_wishes=None)
    else:
        try:
            wishes = validate_additional_wishes(message.text)
        except ValidationError as exc:
            await message.answer(
                f"{exc.message}\n\nПопробуйте ещё раз или нажмите «Пропустить»:"
            )
            return
        await state.update_data(additional_wishes=wishes)

    data = await state.get_data()
    history = _push_history(data, "additional_wishes")
    await state.update_data(_history=history)

    data["brand_name"] = settings.BRAND_NAME
    await state.update_data(data)

    await state.set_state(ApplicationForm.preview)
    preview_text = format_application_preview(data)
    await message.answer(
        preview_text,
        reply_markup=get_confirm_cancel_keyboard(),
    )


@router.message(ApplicationForm.preview, F.text == "✅ Подтвердить заявку")
async def process_confirm(message: Message, state: FSMContext) -> None:
    """Подтверждение и сохранение заявки."""
    data = await state.get_data()

    telegram_user_id = message.from_user.id
    telegram_username = message.from_user.username

    try:
        application_id = await save_application(
            data=data,
            telegram_user_id=telegram_user_id,
            telegram_username=telegram_username,
        )
    except Exception as exc:
        logger.error(
            "Ошибка сохранения заявки пользователя %s: %s",
            telegram_user_id,
            type(exc).__name__,
        )
        await message.answer(
            "Произошла ошибка при сохранении заявки. Попробуйте позже.",
            reply_markup=None,
        )
        from app.bot.handlers.start import get_main_menu_keyboard as _menu
        await message.answer(
            "Главное меню:",
            reply_markup=_menu(),
        )
        return

    # Уведомляем администратора через message.bot (доступен в aiogram 3.x)
    # Ошибка уведомления не блокирует сохранение заявки.
    try:
        await notify_admin(message.bot, application_id, data)
        logger.info(
            "Уведомление администратору о заявке №%d передано на отправку",
            application_id,
        )
    except Exception as exc:
        logger.error(
            "Не удалось инициировать уведомление администратору о заявке №%d: %s",
            application_id,
            type(exc).__name__,
        )

    await state.clear()
    await message.answer(
        f"✅ Ваша заявка №{application_id} принята!\n\n"
        "Благодарим за доверие. Мы свяжемся с вами в ближайшее время "
        "для обсуждения деталей вашего свадебного дня.",
        reply_markup=None,
    )
    from app.bot.handlers.start import get_main_menu_keyboard as _menu
    await message.answer(
        "Главное меню:",
        reply_markup=_menu(),
    )


@router.message(ApplicationForm.preview, F.text == "✏️ Изменить данные")
async def process_edit(message: Message, state: FSMContext) -> None:
    """Возврат к редактированию данных — начинаем с первого шага."""
    data = await state.get_data()
    history = data.get("_history", [])
    await state.clear()
    await state.update_data(_history=history)

    await state.set_state(ApplicationForm.names)
    await message.answer(
        STATE_QUESTIONS[ApplicationForm.names],
        reply_markup=None,
    )
