# Wedding Assistant

Информационная система для автоматизации приёма, хранения и обработки заявок на организацию свадеб.

## Назначение

Система состоит из двух компонентов:
- **Telegram-бот** (aiogram) — приём заявок от молодожёнов пошаговой анкетой.
- **Веб-панель администратора** (FastAPI) — просмотр, фильтрация и управление заявками.

Оба компонента работают с общей базой SQLite.

## Технологический стек

- Python 3.12
- aiogram 3
- FastAPI
- SQLAlchemy 2.0 (async)
- SQLite
- pydantic-settings
- passlib[bcrypt]
- python-jose[cryptography]
- HTML/CSS/JavaScript

Все зависимости совместимы с Python 3.12 и macOS ARM64.

## Структура каталогов

```
app/
  config.py         # Конфигурация (pydantic-settings, переменные окружения)
  database.py       # SQLAlchemy: движок, сессия, инициализация БД
  models/           # SQLAlchemy-модели (applications, admins)
  schemas/          # Pydantic-схемы валидации
  core/             # Безопасность (хеширование паролей, JWT)
  bot/              # Telegram-бот (aiogram, FSM, хендлеры)
  admin/            # Веб-панель (FastAPI, роутеры, шаблоны, статика)
.env                # Локальные переменные окружения (не коммитится)
.env.example        # Пример заполнения .env
requirements.txt    # Зависимости Python
```

## Установка и запуск

1. Клонируйте репозиторий и перейдите в папку проекта.
2. Создайте виртуальное окружение (не глобально):
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
4. Скопируйте `.env.example` в `.env` и заполните реальными значениями.
5. Инициализируйте базу данных:
   ```bash
   python -m app.database
   ```
6. Запустите бота и/или админ-панель (реализуются на следующих этапах).

## Переменные окружения

Все настройки задаются через `.env` без изменения исходного кода:

| Переменная | Назначение | По умолчанию |
|------------|------------|--------------|
| `BOT_TOKEN` | Токен Telegram-бота | обязательно |
| `ADMIN_USERNAME` | Имя администратора веб-панели | `admin` |
| `ADMIN_PASSWORD` | Пароль администратора | обязательно (безопасный) |
| `ADMIN_TELEGRAM_ID` | Telegram ID администратора | необязательно |
| `SECRET_KEY | Секретный ключ для токенов/сессий | обязательно (случайный) |
| `BRAND_NAME` | Название бренда | `Wedding Studio` |
| `ORGANIZER_NAME` | Имя organisтора | `Организатор` |
| `CONTACT_PHONE` | Контактный телефон | необязательно |
| `CONTACT_EMAIL` | Контактный email | необязательно |
| `DATABASE_URL` | Строка подключения к SQLite | `sqlite+aiosqlite:///./wedding.db` |

`SECRET_KEY` и `ADMIN_PASSWORD` не имеют значений по умолчанию в коде. Если указать демонстрационные значения, приложение не запустится (проверка через Pydantic валидаторы).

## Модели базы данных

### Таблица `applications`

- `id` — первичный ключ
- `telegram_user_id` — BigInteger, ID пользователя Telegram
- `telegram_username` — username пользователя в Telegram
- `bride_name`, `groom_name` — имена молодожёнов
- `phone`, `email` — контактные данные клиента
- `wedding_date` — дата свадьбы (type `date`)
- `guest_count` — количество гостей
- `budget` — бюджет (type `Decimal`)
- `style` — стиль свадьбы
- `additional_wishes` — дополнительные пожелания
- `status` — статус заявки (`new`, `confirmed`, `in_progress`, `completed`, `cancelled`) с CheckConstraint
- `created_at`, `updated_at` — временные метки

### Таблица `admins`

- `id` — первичный ключ
- `username` — уникальное имя администратора
- `hashed_password` — bcrypt-хеш пароля
- `is_active` — активность учётной записи
- `created_at`, `updated_at` — временные метки

## Безопасность

- Секретные данные хранятся только в `.env`, никогда не коммитятся в Git.
- Пароли администраторов хешируются bcrypt, никогда не хранятся в открытом виде.
- `SECRET_KEY` и `ADMIN_PASSWORD` валидируются при старте: демонстрационные значения запрещены.
- SQLAlchemy ORM защищает от SQL-инъекций.

## Лицензия

Курсовой проект по дисциплине «Современные технологии программирования».
