# Образ для Telegram-бота и веб-панели администратора Bushee Wedding.
# Оба сервиса используют один и тот же образ, различаются только командой запуска.

FROM python:3.12-slim

# Отключаем создание .pyc и буферизацию вывода, чтобы логи сразу попадали в Docker.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Непривилегированный пользователь, от имени которого работают оба сервиса.
RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 --gid appuser --create-home --shell /usr/sbin/nologin appuser

# Сначала устанавливаем зависимости: слой кешируется, пока не изменится requirements.txt.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Код приложения и файлы миграций Alembic.
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

# Скрипт инициализации общей базы данных (миграции + администратор).
COPY scripts/docker_entrypoint.py /usr/local/bin/docker_entrypoint.py
RUN chmod 0755 /usr/local/bin/docker_entrypoint.py

# Каталог общей SQLite-БД. Именованный Docker volume наследует владельца
# этого каталога, поэтому непривилегированный пользователь сможет писать в БД.
RUN mkdir -p /app/data && chown -R appuser:appuser /app/data

# Дальше все процессы выполняются от непривилегированного пользователя.
USER appuser

EXPOSE 8000

# ENTRYPOINT подготавливает БД, затем заменяет себя командой из CMD/Compose.
ENTRYPOINT ["python", "/usr/local/bin/docker_entrypoint.py"]
CMD ["uvicorn", "app.admin.main:app", "--host", "0.0.0.0", "--port", "8000"]
