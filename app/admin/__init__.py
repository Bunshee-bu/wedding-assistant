"""Пакет веб-панели администратора Wedding Assistant."""

from fastapi.templating import Jinja2Templates

# Общий экземпляр шаблонизатора для всех роутеров, чтобы
# пользовательские фильтры (например, format_budget) были доступны везде.
templates = Jinja2Templates(directory="app/admin/templates")
