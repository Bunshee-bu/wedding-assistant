"""Сервис для управления заявками через веб-панель администратора."""

from datetime import date

from sqlalchemy import func, or_, select

from app.database import async_session
from app.models.application import Application, ApplicationStatus


def _build_applications_query(
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
):
    """Создаёт запрос заявок с общими фильтрами и сортировкой.

    Используется и для постраничного списка, и для экспорта CSV,
    чтобы оба сценария всегда учитывали одинаковые параметры.
    """
    query = select(Application)

    # Поиск по данным заявки
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            or_(
                Application.bride_name.ilike(search_pattern),
                Application.groom_name.ilike(search_pattern),
                Application.city.ilike(search_pattern),
                Application.phone.ilike(search_pattern),
                Application.email.ilike(search_pattern),
                Application.telegram_username.ilike(search_pattern),
            )
        )

    # Фильтр по статусу (недопустимые значения игнорируются)
    if status and status in ApplicationStatus.choices():
        query = query.where(Application.status == status)

    # Сортировка с безопасным значением по умолчанию
    sort_column = getattr(Application, sort_by, Application.created_at)
    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    return query


async def list_applications(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> dict:
    """Возвращает отфильтрованный и отсортированный список заявок с пагинацией.

    Args:
        page: Номер страницы (начиная с 1).
        page_size: Количество заявок на страницу.
        search: Поиск по именам, городу, телефону, email.
        status: Фильтр по статусу.
        sort_by: Поле сортировки (created_at, wedding_date).
        sort_order: Направление сортировки (asc, desc).

    Returns:
        Словарь со списком заявок, общим количеством и метаданными пагинации.
    """
    async with async_session() as session:
        query = _build_applications_query(
            search=search,
            status=status,
            sort_by=sort_by,
            sort_order=sort_order,
        )

        # Общее количество считаем без сортировки и пагинации
        count_query = select(func.count()).select_from(query.order_by(None).subquery())
        total_result = await session.execute(count_query)
        total = total_result.scalar() or 0

        # Пагинация
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await session.execute(query)
        applications = result.scalars().all()

        total_pages = (total + page_size - 1) // page_size if total else 0

        return {
            "applications": applications,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
        }


async def list_applications_for_export(
    search: str | None = None,
    status: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
) -> list[Application]:
    """Возвращает все заявки, подходящие под поиск, фильтр и сортировку.

    В отличие от list_applications, не применяет пагинацию: экспорт CSV
    должен содержать все совпавшие записи, а не только текущую страницу.
    """
    async with async_session() as session:
        query = _build_applications_query(
            search=search,
            status=status,
            sort_by=sort_by,
            sort_order=sort_order,
        )
        result = await session.execute(query)
        return list(result.scalars().all())


async def get_application_by_id(application_id: int) -> Application | None:
    """Возвращает заявку по ID или None, если не найдена."""
    async with async_session() as session:
        result = await session.execute(
            select(Application).where(Application.id == application_id)
        )
        return result.scalar_one_or_none()


async def update_application_status(application_id: int, new_status: str) -> Application | None:
    """Обновляет статус заявки.

    Args:
        application_id: ID заявки.
        new_status: Новый статус (должен быть в ApplicationStatus.choices()).

    Returns:
        Обновлённый объект заявки или None, если не найдена.
    """
    if new_status not in ApplicationStatus.choices():
        return None

    async with async_session() as session:
        result = await session.execute(
            select(Application).where(Application.id == application_id)
        )
        app = result.scalar_one_or_none()
        if app is None:
            return None

        app.status = new_status
        await session.commit()
        await session.refresh(app)
        return app
