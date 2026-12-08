#!/usr/bin/env python3
"""Инициализация общей базы данных перед запуском сервиса в Docker.

Скрипт используется как ENTRYPOINT для обоих контейнеров (веб-панель и бот).
Он сериализует инициализацию через файловую блокировку на общем volume,
поэтому одновременный старт двух сервисов не приводит к конфликтам:

1. применяет миграции Alembic (или фиксирует ревизию для БД, созданной
   через SQLAlchemy create_all);
2. создаёт недостающие таблицы и администратора из переменных окружения.

Секреты не логируются. После инициализации процесс заменяется командой
сервиса, чтобы сигналы Docker попадали непосредственно приложению.
"""

import fcntl
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

# Путь к файлу блокировки внутри общего volume с базой данных.
LOCK_FILE_NAME = ".db-init.lock"


def resolve_db_path() -> Path:
    """Определяет абсолютный путь к файлу SQLite из DATABASE_URL."""
    database_url = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///./wedding.db")
    database = make_url(database_url).database
    if not database:
        raise SystemExit("Не удалось определить путь к SQLite из DATABASE_URL")

    path = Path(database)
    if not path.is_absolute():
        path = Path.cwd() / path
    return path


def table_exists(connection: sqlite3.Connection, name: str) -> bool:
    """Проверяет наличие таблицы в базе данных SQLite."""
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    return row is not None


def run_command(command: list[str]) -> None:
    """Запускает команду и завершает скрипт при ошибке."""
    print(f"[init] Запуск: {' '.join(command)}", flush=True)
    subprocess.run(command, check=True)


def apply_migrations(db_path: Path) -> None:
    """Применяет миграции Alembic с учётом состояния существующей базы.

    Если база уже создана через create_all и не содержит alembic_version,
    сначала фиксируем текущую ревизию (stamp head), чтобы не создавать
    существующие таблицы повторно. Данные при этом не изменяются.
    """
    has_version_table = False
    has_application_tables = False

    if db_path.exists():
        connection = sqlite3.connect(db_path)
        try:
            has_version_table = table_exists(connection, "alembic_version")
            has_application_tables = table_exists(connection, "applications") or (
                table_exists(connection, "admins")
            )
        finally:
            connection.close()

    if has_application_tables and not has_version_table:
        print("[init] База создана вне Alembic: фиксируем ревизию head", flush=True)
        run_command(["alembic", "stamp", "head"])
    else:
        run_command(["alembic", "upgrade", "head"])


def main() -> None:
    """Инициализирует БД под блокировкой и запускает команду сервиса."""
    db_path = resolve_db_path()
    data_dir = db_path.parent
    data_dir.mkdir(parents=True, exist_ok=True)

    lock_path = data_dir / LOCK_FILE_NAME
    with open(lock_path, "w", encoding="utf-8") as lock_file:
        # Монопольная блокировка: второй контейнер ждёт завершения инициализации.
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            apply_migrations(db_path)
            # create_all + создание администратора из настроек (идемпотентно).
            run_command([sys.executable, "-m", "app.database"])
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    # Команда сервиса из Dockerfile CMD или docker-compose.
    service_command = sys.argv[1:]
    if not service_command:
        service_command = [
            "uvicorn",
            "app.admin.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
        ]

    print(f"[init] Запуск сервиса: {' '.join(service_command)}", flush=True)
    # exec заменяет текущий процесс: приложение становится PID 1 и получает сигналы.
    os.execvp(service_command[0], service_command)


if __name__ == "__main__":
    main()
