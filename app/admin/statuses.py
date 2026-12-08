"""Русскоязычные названия и цвета статусов заявок для веб-панели."""

from app.models.application import ApplicationStatus

# Единый источник русских подписей для всех HTML-шаблонов веб-панели
STATUS_LABELS = {
    ApplicationStatus.NEW: "Новая",
    ApplicationStatus.IN_PROGRESS: "В работе",
    ApplicationStatus.CONFIRMED: "Подтверждена",
    ApplicationStatus.COMPLETED: "Завершена",
    ApplicationStatus.CANCELLED: "Отменена",
}

# Цвета статусов для диаграмм и бейджей
STATUS_COLORS = {
    ApplicationStatus.NEW: "#70263D",
    ApplicationStatus.IN_PROGRESS: "#b45309",
    ApplicationStatus.CONFIRMED: "#2d6a4f",
    ApplicationStatus.COMPLETED: "#1d4ed8",
    ApplicationStatus.CANCELLED: "#8a8a8a",
}
