"""Вспомогательные утилиты для форматирования вывода бота.

Обеспечивают безопасное экранирование пользовательского текста
при HTML-форматировании, форматирование дат, статусов, бюджета,
телефонов и прочего.
"""

from html import escape
from datetime import date, datetime
from decimal import Decimal
import re


def escape_html(text: str | None) -> str:
    """Безопасное экранирование строки для вставки в HTML-сообщение Telegram.

    Заменяет спецсимволы (&, <, >, ") на HTML-сущности, чтобы предотвратить
    искажение разметки и внедрение произвольного HTML от пользователя.
    """
    if text is None:
        return ""
    return escape(str(text))


def format_date_ru(value: date | None) -> str:
    """Форматирует дату в человекочитаемый вид на русском языке."""
    if value is None:
        return "не указано"
    months = [
        "января",
        "февраля",
        "марта",
        "апреля",
        "мая",
        "июня",
        "июля",
        "августа",
        "сентября",
        "октября",
        "ноября",
        "декабря",
    ]
    return f"{value.day} {months[value.month - 1]} {value.year} года"


def format_status_ru(status: str) -> str:
    """Переводит технический статус заявки на русский язык."""
    status_map = {
        "new": "Новая",
        "confirmed": "Подтверждена",
        "in_progress": "В работе",
        "completed": "Завершена",
        "cancelled": "Отменена",
    }
    return status_map.get(status, status)


def format_budget(value: Decimal | int | float | None) -> str:
    """Форматирует бюджет с разделителями разрядов и символом рубля.

    Пример: Decimal('850000.00') → "850 000 ₽"
    """
    if value is None:
        return "не указан"
    amount = Decimal(str(value))
    # Целая часть с разделителями пробелами
    integer_part = f"{int(amount):,}".replace(",", " ")
    return f"{integer_part} ₽"


def format_phone_ru(value: str | None) -> str:
    """Форматирует российский телефон в виде +7 (900) 000-00-00.

    Поддерживает международные номера — возвращает как есть, если не
    соответствует российскому формату.
    """
    if value is None:
        return "не указан"
    digits = re.sub(r"\D", "", value)

    # Российский номер: 8XXXXXXXXXX (10 цифр) или 7XXXXXXXXXX (11 цифр с кодом страны)
    if digits.startswith("8") and len(digits) == 11:
        digits = "7" + digits[1:]
    if digits.startswith("7") and len(digits) == 11:
        return f"+7 ({digits[1:4]}) {digits[4:7]}-{digits[7:9]}-{digits[9:11]}"

    # Международный номер — возвращаем исходное значение
    return value


def format_application_preview(data: dict) -> str:
    """Форматирует заполненные данные анкеты для предпросмотра.

    Все пользовательские строки экранируются через escape_html
    перед вставкой в HTML-разметку сообщения.
    """
    lines = [
        f"<b>{escape_html(data.get('brand_name', 'Wedding Studio'))}</b>",
        "",
        "✨ <b>Ваша анкета на организацию свадьбы</b>",
        "",
    ]

    names = data.get("names", "")
    if names:
        lines.append(f"👰 <b>Молодожёны:</b> {escape_html(names)}")

    wedding_date = data.get("wedding_date")
    if wedding_date:
        lines.append(f"📅 <b>Дата свадьбы:</b> {format_date_ru(wedding_date)}")

    city = data.get("city")
    if city:
        lines.append(f"📍 <b>Город / место проведения:</b> {escape_html(city)}")

    guest_count = data.get("guest_count")
    if guest_count is not None:
        lines.append(f"👥 <b>Количество гостей:</b> {guest_count}")

    budget = data.get("budget")
    if budget is not None:
        lines.append(f"💰 <b>Планируемый бюджет:</b> {format_budget(budget)}")

    style = data.get("style")
    if style:
        lines.append(f"🎨 <b>Стиль свадьбы:</b> {escape_html(style)}")

    phone = data.get("phone")
    if phone:
        lines.append(f"📞 <b>Контактный телефон:</b> {format_phone_ru(phone)}")

    email = data.get("email")
    if email:
        lines.append(f"✉️ <b>Email:</b> {escape_html(email)}")

    wishes = data.get("additional_wishes")
    if wishes:
        lines.append(f"📝 <b>Пожелания:</b> {escape_html(wishes)}")

    lines.append("")
    lines.append("Все данные указаны верно? Подтвердите отправку заявки.")

    return "\n".join(lines)


def format_application_list(applications: list[dict]) -> str:
    """Форматирует список заявок пользователя для вывода в сообщении."""
    if not applications:
        return (
            "✨ У вас пока нет заявок.\n\n"
            "Создайте первую заявку, нажав «Организовать свадьбу»."
        )

    lines = ["📋 <b>Ваши заявки</b>", ""]
    for app in applications:
        num = app.get("id", "—")
        date_str = format_date_ru(app.get("wedding_date"))
        status_ru = format_status_ru(app.get("status", "new"))
        lines.append(
            f"№{num} — {date_str} — статус: {status_ru}"
        )
    lines.append("")
    lines.append("Выберите заявку из списка ниже для просмотра подробностей.")

    return "\n".join(lines)


def format_application_detail(app: dict, brand_name: str = "Wedding Studio") -> str:
    """Форматирует подробную информацию о заявке."""
    lines = [
        f"<b>{escape_html(brand_name)} — Заявка №{app.get('id', '—')}</b>",
        "",
    ]

    names = app.get("bride_name") and app.get("groom_name")
    if names:
        bride = escape_html(app.get("bride_name", ""))
        groom = escape_html(app.get("groom_name", ""))
        lines.append(f"👰 <b>Молодожёны:</b> {bride} и {groom}")

    if app.get("wedding_date"):
        lines.append(f"📅 <b>Дата свадьбы:</b> {format_date_ru(app['wedding_date'])}")

    if app.get("city"):
        lines.append(f"📍 <b>Город / место проведения:</b> {escape_html(app['city'])}")

    if app.get("guest_count") is not None:
        lines.append(f"👥 <b>Количество гостей:</b> {app['guest_count']}")

    if app.get("budget") is not None:
        lines.append(f"💰 <b>Бюджет:</b> {format_budget(app['budget'])}")

    if app.get("style"):
        lines.append(f"🎨 <b>Стиль свадьбы:</b> {escape_html(app['style'])}")

    if app.get("phone"):
        lines.append(f"📞 <b>Телефон:</b> {format_phone_ru(app['phone'])}")

    if app.get("email"):
        lines.append(f"✉️ <b>Email:</b> {escape_html(app['email'])}")

    if app.get("additional_wishes"):
        lines.append(f"📝 <b>Пожелания:</b> {escape_html(app['additional_wishes'])}")

    lines.append("")
    lines.append(f"Статус заявки: {format_status_ru(app.get('status', 'new'))}")

    return "\n".join(lines)


def format_admin_notification(application_id: int, data: dict, brand_name: str) -> str:
    """Форматирует уведомление администратору о новой заявке."""
    names = data.get("names", "не указано")
    wedding_date = data.get("wedding_date")
    date_str = wedding_date.strftime("%d.%m.%Y") if wedding_date else "не указано"
    city = data.get("city", "не указано")
    guest_count = data.get("guest_count", "не указано")
    budget = data.get("budget")
    budget_str = format_budget(budget) if budget is not None else "не указан"
    style = data.get("style", "не указан")
    phone = data.get("phone", "не указан")

    return (
        f"💍 <b>Новая заявка в {escape_html(brand_name)}</b>\n"
        f"№{application_id}\n\n"
        f"👰 Молодожёны: {escape_html(names)}\n"
        f"📅 Дата: {date_str}\n"
        f"📍 Город / место: {escape_html(city)}\n"
        f"👥 Гостей: {guest_count}\n"
        f"💰 Бюджет: {budget_str}\n"
        f"🎨 Стиль: {escape_html(style)}\n"
        f"📞 Телефон: {format_phone_ru(phone)}\n"
    )
