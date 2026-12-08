"""Конфигурация приложения Wedding Assistant.

Все настройки загружаются из переменных окружения (.env) с помощью
pydantic-settings. Секретные данные не хранятся в исходном коде.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Настройки приложения, загружаемые из окружения."""

    # --- Telegram-бот ---
    BOT_TOKEN: str
    ADMIN_TELEGRAM_ID: int | None = None

    # --- Администратор веб-панели ---
    # ADMIN_PASSWORD не имеет значения по умолчанию: обязательно задать в .env.
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str

    # --- Безопасность ---
    # SECRET_KEY не имеет значения по умолчанию: обязательно задать в .env.
    SECRET_KEY: str

    # --- Бренд и контакты (меняются без правки кода) ---
    BRAND_NAME: str = "Wedding Studio"
    ORGANIZER_NAME: str = "Организатор"
    CONTACT_PHONE: str | None = None
    CONTACT_EMAIL: str | None = None

    # --- База данных ---
    DATABASE_URL: str = "sqlite+aiosqlite:///./wedding.db"

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Запрещает использование демонстрационного или пустого секретного ключа."""
        forbidden = {
            "change-me-in-production",
            "super-secret-key-change-me-in-production",
            "",
        }
        if v in forbidden:
            raise ValueError(
                "SECRET_KEY не должен быть демонстрационным или пустым. "
                "Задайте случайное значение в .env"
            )
        return v

    @field_validator("ADMIN_PASSWORD")
    @classmethod
    def validate_admin_password(cls, v: str) -> str:
        """Запрещает использование демонстрационного или пустого пароля администратора."""
        forbidden = {"changeme", "changeme123", "admin", "password", ""}
        if v in forbidden:
            raise ValueError(
                "ADMIN_PASSWORD не должен быть демонстрационным или пустым. "
                "Задайте надёжное значение в .env"
            )
        return v

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
