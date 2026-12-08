"""Валидация вводимых пользователем данных анкеты."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


class ValidationError(Exception):
    """Исключение при ошибке валидации поля анкеты."""

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def validate_names(value: str) -> str:
    """Валидация имён молодожёнов.

    Проверяет, что строка не пустая и не превышает разумную длину.
    Ожидается формат «Имя и Имя» с возможностью составных имён.
    """
    value = " ".join(value.split())  # Убираем лишние пробелы
    if not value:
        raise ValidationError("Имена не могут быть пустыми. Введите имена молодожёнов.")
    if len(value) > 256:
        raise ValidationError("Имена слишком длинные (максимум 256 символов).")
    return value


def split_names(names: str) -> tuple[str | None, str | None]:
    """Разбивает строку с именами на невесту и жениха.

    Ожидается формат «Имя и Имя» (разделитель — слово «и»).
    Поддерживает составные имена и лишние пробелы.
    Пример: «Анна и Александр» → («Анна», «Александр»)
    Пример: «Мария-Елена и Иван Петрович» → («Мария-Елена», «Иван Петрович»)

    Args:
        names: Строка с именами молодожёнов.

    Returns:
        Кортеж (имя_невесты, имя_жениха). Если разделитель «и» не найден,
        вся строка возвращается как имя невесты, имя жениха — None.
    """
    names = names.strip()
    if not names:
        return None, None

    # Ищем разделитель «и» (отдельное слово, с учётом пробелов по краям)
    import re
    match = re.split(r"\s+и\s+", names, maxsplit=1, flags=re.IGNORECASE)
    if len(match) == 2:
        bride = match[0].strip() or None
        groom = match[1].strip() or None
        return bride, groom

    # Разделитель не найден — вся строка как имя невесты
    return names, None


def validate_wedding_date(value: str) -> date:
    """Валидация даты свадьбы.

    Проверяет формат ДД.ММ.ГГГГ, что дата корректна и не в прошлом.
    """
    value = value.strip()
    try:
        parsed = datetime.strptime(value, "%d.%m.%Y").date()
    except ValueError:
        raise ValidationError(
            "Неверный формат даты. Введите дату в формате ДД.ММ.ГГГГ (например, 15.06.2025)."
        )
    today = date.today()
    if parsed < today:
        raise ValidationError(
            "Дата свадьбы не может быть в прошлом. Укажите будущую дату."
        )
    return parsed


def validate_city(value: str) -> str:
    """Валидация города или места проведения."""
    value = value.strip()
    if not value:
        raise ValidationError("Город/место проведения не может быть пустым.")
    if len(value) > 128:
        raise ValidationError("Название города слишком длинное (максимум 128 символов).")
    return value


def validate_guest_count(value: str) -> int:
    """Валидация количества гостей.

    Должно быть положительным целым числом, не более 10 000.
    """
    value = value.strip()
    try:
        count = int(value)
    except ValueError:
        raise ValidationError(
            "Количество гостей должно быть целым числом. Введите число (например, 50)."
        )
    if count <= 0:
        raise ValidationError("Количество гостей должно быть больше нуля.")
    if count > 10000:
        raise ValidationError("Количество гостей слишком велико (максимум 10 000).")
    return count


def validate_budget(value: str) -> Decimal:
    """Валидация бюджета с использованием Decimal.

    Должно быть положительное число с двумя десятичными знаками.
    """
    value = value.strip().replace(" ", "").replace(",", ".")
    try:
        budget = Decimal(value)
    except InvalidOperation:
        raise ValidationError(
            "Неверный формат бюджета. Введите число (например, 150000.00)."
        )
    if budget <= 0:
        raise ValidationError("Бюджет должен быть больше нуля.")
    return budget


def validate_style(value: str) -> str:
    """Валидация стиля свадьбы."""
    value = value.strip()
    if not value:
        raise ValidationError("Стиль свадьбы не может быть пустым.")
    if len(value) > 128:
        raise ValidationError("Название стиля слишком длинное (максимум 128 символов).")
    return value


def validate_phone(value: str) -> str:
    """Валидация контактного телефона.

    Допускает цифры, плюс, скобки, пробелы и дефисы.
    """
    value = value.strip()
    if not value:
        raise ValidationError("Телефон не может быть пустым.")
    # Убираем форматирующие символы для проверки
    digits_only = re.sub(r"[^\d+]", "", value)
    if len(digits_only) < 7:
        raise ValidationError(
            "Номер телефона слишком короткий. Введите корректный номер."
        )
    if len(digits_only) > 20:
        raise ValidationError(
            "Номер телефона слишком длинный. Проверьте введённые данные."
        )
    return value


def validate_email(value: str) -> str:
    """Валидация email (опциональное поле)."""
    value = value.strip()
    if not value:
        return ""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, value):
        raise ValidationError(
            "Неверный формат email. Введите корректный адрес (например, mail@example.com)."
        )
    if len(value) > 128:
        raise ValidationError("Email слишком длинный (максимум 128 символов).")
    return value


def validate_additional_wishes(value: str) -> str:
    """Валидация дополнительных пожеланий (опциональное поле)."""
    value = value.strip()
    if len(value) > 1000:
        raise ValidationError(
            "Пожелания слишком длинные (максимум 1000 символов)."
        )
    return value


def validate_text_length(value: str, max_length: int, field_name: str) -> str:
    """Общая валидация длины текстового поля."""
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(
            f"Поле «{field_name}» слишком длинное (максимум {max_length} символов)."
        )
    return value
