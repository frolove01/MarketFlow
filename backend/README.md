# Trader Mini Backend

Минимальная структура бэкенда для проекта Trader Mini.

Запуск (схема БД создаётся миграциями Alembic, приложение таблицы не создаёт):

```bash
cd backend
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Тесты (временная SQLite, `backend/.env` не читается):

```bash
cd backend
python -m pytest
```

Новая миграция: `alembic revision -m "описание"` (файл в `migrations/versions/`), затем `alembic upgrade head`.

Seed:

```bash
python seed.py
```

Парсер ForexFactory:

```bash
python -m app.jobs.parse_forexfactory
```

Парсинг из локального HTML для отладки:

```bash
python -m app.jobs.parse_forexfactory --html tests/fixtures/forexfactory_calendar_sample.html
```

Если обычная HTTP-загрузка не подходит, можно использовать Playwright:

```bash
python -m playwright install chromium
python -m app.jobs.parse_forexfactory --browser --save-html forexfactory_calendar.html
```

PostgreSQL URL example:

```bash
DATABASE_URL=postgresql+psycopg://trader:trader@localhost:5432/trader_mini
```
