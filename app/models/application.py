"""Модель заявки на организацию свадьбы (таблица applications)."""

from datetime import date
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base import TimestampMixin


class ApplicationStatus:
    """Возможные статусы заявки.

    new - новая заявка (по умолчанию после создания)
    confirmed - подтверждённая organisтором
    in_progress - в работе
    completed - завершённая
    cancelled - отменённая
    """

    NEW = "new"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

    @classmethod
    def choices(cls) -> list[str]:
        """Возвращает список всех допустимых статусов."""
        return [
            cls.NEW,
            cls.CONFIRMED,
            cls.IN_PROGRESS,
            cls.COMPLETED,
            cls.CANCELLED,
        ]


class Application(Base, TimestampMixin):
    """Заявка молодожёнов на организацию свадьбы.

    Хранит данные анкеты, заполняемой через Telegram-бота,
    и текущий статус обработки на стороне администратора.
    """

    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Идентификатор пользователя в Telegram (BigInteger из-за больших значений id Telegram).
    # Может быть NULL при ручном создании заявки.
    telegram_user_id: Mapped[int | None] = mapped_column(
        BigInteger, nullable=True, index=True
    )

    # Имя пользователя в Telegram (username без @)
    telegram_username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Контактные данные клиента (из анкеты)
    bride_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    groom_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Параметры свадьбы
    wedding_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    guest_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    budget: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    style: Mapped[str | None] = mapped_column(String(128), nullable=True)
    additional_wishes: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Статус обработки заявки
    status: Mapped[str] = mapped_column(
        String(32),
        default=ApplicationStatus.NEW,
        nullable=False,
        index=True,
    )

    __table_args__ = (
        CheckConstraint(
            status.in_(ApplicationStatus.choices()),
            name="chk_application_status",
        ),
    )
