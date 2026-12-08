"""Модель администратора веб-панели (таблица admins)."""

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base import TimestampMixin


class Admin(Base, TimestampMixin):
    """Учётная запись администратора для входа в веб-панель.

    Пароль хранится только в виде bcrypt-хеша, никогда в открытом виде.
    """

    __tablename__ = "admins"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
