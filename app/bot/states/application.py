"""Состояния конечного автомата (FSM) для анкеты заявки на организацию свадьбы.

Каждое состояние соответствует одному шагу заполнения анкеты.
История посещённых состояний сохраняется в данных FSM для поддержки
кнопки «Назад».
"""

from aiogram.fsm.state import State, StatesGroup


class ApplicationForm(StatesGroup):
    """Группа состояний для пошагового заполнения анкеты свадебной заявки."""

    names = State()  # Имена молодожёнов
    wedding_date = State()  # Дата свадьбы
    city = State()  # Город или место проведения
    guest_count = State()  # Количество гостей
    budget = State()  # Планируемый бюджет
    style = State()  # Желаемый стиль свадьбы
    contact_phone = State()  # Контактный телефон
    contact_email = State()  # Email (опционально)
    additional_wishes = State()  # Дополнительные пожелания
    preview = State()  # Предпросмотр и подтверждение заявки
