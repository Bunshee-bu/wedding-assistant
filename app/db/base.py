"""Базовый декларативный класс для всех SQLAlchemy-моделей.

Вынесен в отдельный модуль, чтобы модели могли импортировать Base
не завися от app.database (исключает циклические импорты).
"""

from sqlalchemy.orm import declarative_base

Base = declarative_base()
