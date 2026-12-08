"""add_city_column_to_applications

Revision ID: ff7b42683388
Revises: 
Create Date: 2026-12-08 03:56:03.704355

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "ff7b42683388"
down_revision: Union[str, Sequence[str], None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Добавляет колонку city в таблицу applications.

    Безопасная миграция: только добавление новойnullable-колонки,
    существующие данные не удаляются и не изменяются.
    """
    op.add_column(
        "applications",
        sa.Column("city", sa.String(length=128), nullable=True),
    )


def downgrade() -> None:
    """Удаляет колонку city из таблицы applications."""
    op.drop_column("applications", "city")
