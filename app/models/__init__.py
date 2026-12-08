"""Пакет моделей SQLAlchemy.

Экспортирует все модели для удобного импорта в других модулях.
"""

from app.models.admin import Admin
from app.models.application import Application

__all__ = ["Admin", "Application"]
