"""Расчёт аналитики по заявкам для веб-панели администратора.

Все показатели вычисляются на основании данных из базы. При отсутствии
заявок или незаполненных значениях возвращаются нули и пустые списки,
чтобы страница корректно работала без деления на ноль.
"""

import math
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select

from app.admin.statuses import STATUS_COLORS, STATUS_LABELS
from app.database import async_session
from app.models.application import Application, ApplicationStatus

# Количество строк в рейтингах городов и стилей
TOP_LIMIT = 5

# Параметры кольцевой диаграммы
DONUT_RADIUS = 54
DONUT_CIRCUMFERENCE = 2 * math.pi * DONUT_RADIUS

# Русские названия месяцев для подписей диаграммы
MONTH_NAMES = [
    "Январь",
    "Февраль",
    "Март",
    "Апрель",
    "Май",
    "Июнь",
    "Июль",
    "Август",
    "Сентябрь",
    "Октябрь",
    "Ноябрь",
    "Декабрь",
]

MONTH_SHORT_NAMES = [
    "Янв",
    "Фев",
    "Мар",
    "Апр",
    "Май",
    "Июн",
    "Июл",
    "Авг",
    "Сен",
    "Окт",
    "Ноя",
    "Дек",
]


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    """Сдвигает год и месяц на указанное количество месяцев."""
    month_index = year * 12 + (month - 1) + delta
    return month_index // 12, month_index % 12 + 1


def _get_month_periods(today: date) -> list[tuple[int, int, str, str]]:
    """Возвращает текущий и пять предыдущих календарных месяцев.

    Каждый элемент содержит год, номер месяца, полное и короткое
    русскоязычное название для подписи на диаграмме.
    """
    periods = []
    for offset in range(-5, 1):
        year, month = _shift_month(today.year, today.month, offset)
        periods.append(
            (
                year,
                month,
                f"{MONTH_NAMES[month - 1]} {year}",
                MONTH_SHORT_NAMES[month - 1],
            )
        )
    return periods


async def get_analytics() -> dict:
    """Собирает все показатели страницы аналитики.

    Returns:
        Словарь с карточками показателей, распределением по статусам,
        данными по месяцам и рейтингами городов и стилей.
    """
    today = date.today()

    async with async_session() as session:
        # Общие показатели: количество заявок, бюджеты и гости
        totals_result = await session.execute(
            select(
                func.count(Application.id),
                func.coalesce(func.sum(Application.budget), 0),
                func.count(Application.budget),
                func.coalesce(func.sum(Application.guest_count), 0),
            )
        )
        total, total_budget_raw, budget_count, total_guests = totals_result.one()

        total = int(total or 0)
        budget_count = int(budget_count or 0)
        total_guests = int(total_guests or 0)
        total_budget = Decimal(str(total_budget_raw or 0))

        # Средний бюджет считаем только по заявкам с заполненным бюджетом
        if budget_count > 0:
            average_budget = (total_budget / Decimal(budget_count)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        else:
            average_budget = Decimal("0.00")

        # Количество подтверждённых заявок и процент от общего числа
        confirmed_result = await session.execute(
            select(func.count(Application.id)).where(
                Application.status == ApplicationStatus.CONFIRMED
            )
        )
        confirmed_count = int(confirmed_result.scalar() or 0)
        confirmed_percent = (
            round(confirmed_count / total * 100, 1) if total else 0.0
        )

        # Распределение по статусам (включая статусы с нулевым количеством)
        status_result = await session.execute(
            select(Application.status, func.count(Application.id)).group_by(
                Application.status
            )
        )
        status_counts = {status: count for status, count in status_result.all()}

        status_distribution = []
        dash_offset = 0.0
        for status_value in ApplicationStatus.choices():
            count = int(status_counts.get(status_value, 0))
            percent = round(count / total * 100, 1) if total else 0.0
            dash_length = (
                DONUT_CIRCUMFERENCE * count / total if total else 0.0
            )
            status_distribution.append(
                {
                    "status": status_value,
                    "label": STATUS_LABELS.get(status_value, status_value),
                    "color": STATUS_COLORS.get(status_value, "#8a8a8a"),
                    "count": count,
                    "percent": percent,
                    "dasharray": (
                        f"{dash_length:.2f} "
                        f"{DONUT_CIRCUMFERENCE - dash_length:.2f}"
                    ),
                    "dashoffset": f"{-dash_offset:.2f}",
                }
            )
            dash_offset += dash_length

        # Поступление заявок за текущий и пять предыдущих календарных месяцев
        periods = _get_month_periods(today)
        first_year, first_month = _shift_month(today.year, today.month, -5)
        next_year, next_month = _shift_month(today.year, today.month, 1)
        period_start = date(first_year, first_month, 1)
        period_end = date(next_year, next_month, 1)

        month_expr = func.strftime("%Y-%m", Application.created_at)
        monthly_result = await session.execute(
            select(month_expr, func.count(Application.id))
            .where(
                Application.created_at >= period_start,
                Application.created_at < period_end,
            )
            .group_by(month_expr)
        )
        monthly_counts = {
            month_key: int(count)
            for month_key, count in monthly_result.all()
        }

        monthly = []
        for year, month, label, short_label in periods:
            month_key = f"{year:04d}-{month:02d}"
            monthly.append(
                {
                    "label": label,
                    "short_label": short_label,
                    "year": year,
                    "count": monthly_counts.get(month_key, 0),
                }
            )

        monthly_max = max((item["count"] for item in monthly), default=0)
        for item in monthly:
            item["height"] = (
                round(item["count"] / monthly_max * 100, 1)
                if monthly_max
                else 0.0
            )

        # Популярные города (пустые значения не учитываются)
        cities_result = await session.execute(
            select(Application.city, func.count(Application.id).label("count"))
            .where(Application.city.is_not(None), Application.city != "")
            .group_by(Application.city)
            .order_by(func.count(Application.id).desc(), Application.city.asc())
            .limit(TOP_LIMIT)
        )
        cities = [
            {"name": city, "count": int(count)}
            for city, count in cities_result.all()
        ]

        # Популярные свадебные стили (пустые значения не учитываются)
        styles_result = await session.execute(
            select(Application.style, func.count(Application.id).label("count"))
            .where(Application.style.is_not(None), Application.style != "")
            .group_by(Application.style)
            .order_by(func.count(Application.id).desc(), Application.style.asc())
            .limit(TOP_LIMIT)
        )
        styles = [
            {"name": style, "count": int(count)}
            for style, count in styles_result.all()
        ]

    return {
        "total": total,
        "total_budget": total_budget,
        "average_budget": average_budget,
        "confirmed_count": confirmed_count,
        "confirmed_percent": confirmed_percent,
        "total_guests": total_guests,
        "status_distribution": status_distribution,
        "monthly": monthly,
        "monthly_max": monthly_max,
        "cities": cities,
        "styles": styles,
    }
