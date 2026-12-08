"""Сервис для получения статистики дашборда администратора."""

from datetime import date, timedelta

from sqlalchemy import func, select

from app.database import async_session
from app.models.application import Application, ApplicationStatus


async def get_dashboard_stats() -> dict:
    """Возвращает статистику для главной панели администратора.

    Включает:
    - общее количество заявок;
    - количество заявок по каждому статусу;
    - последние 5 поступивших заявок;
    - ближайшие 5 свадеб (будущие даты, отсортированные по дате).

    Returns:
        Словарь со статистикой и списками заявок.
    """
    async with async_session() as session:
        # Общее количество
        total_result = await session.execute(select(func.count(Application.id)))
        total = total_result.scalar() or 0

        # По статусам
        status_counts = {}
        for status in ApplicationStatus.choices():
            result = await session.execute(
                select(func.count(Application.id)).where(Application.status == status)
            )
            status_counts[status] = result.scalar() or 0

        # Последние заявки (по дате создания)
        recent_result = await session.execute(
            select(Application)
            .order_by(Application.created_at.desc())
            .limit(5)
        )
        recent_applications = recent_result.scalars().all()

        # Ближайшие свадьбы (будущие даты, отсортировано по дате свадьбы)
        today = date.today()
        upcoming_result = await session.execute(
            select(Application)
            .where(Application.wedding_date >= today)
            .order_by(Application.wedding_date.asc())
            .limit(5)
        )
        upcoming_applications = upcoming_result.scalars().all()

        return {
            "total": total,
            "new": status_counts.get(ApplicationStatus.NEW, 0),
            "in_progress": status_counts.get(ApplicationStatus.IN_PROGRESS, 0),
            "confirmed": status_counts.get(ApplicationStatus.CONFIRMED, 0),
            "completed": status_counts.get(ApplicationStatus.COMPLETED, 0),
            "cancelled": status_counts.get(ApplicationStatus.CANCELLED, 0),
            "recent_applications": recent_applications,
            "upcoming_applications": upcoming_applications,
        }
