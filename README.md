# MarketFlow (Trader Mini App)

MVP Telegram Mini App для трейдеров: торговые сессии, состояние рынка и экономические события с ForexFactory в одном окне.

Идея выросла из моей торговой практики: перед сделкой нужно понимать, какая сессия открыта и не выходят ли важные новости. Обычно для этого держат открытыми несколько сайтов, здесь всё собрано в Telegram.

Сейчас переделываю фронтенд.

## Что умеет

- показывает активные торговые сессии и состояние рынка
- подтягивает экономический календарь ForexFactory, парсер обновляет данные каждые 3 часа
- фильтрует события по важности (HIGH / MEDIUM / LOW) и валютам
- хранит настройки пользователя: часовой пояс, фильтры, окно новостей (24 ч, 48 ч, неделя)
- по команде /start бот присылает кнопку открытия приложения

## Моя роль

Придумал продукт и бизнес-логику: состояния рынка, торговые сессии, приоритеты событий, правила ограничения торговли вокруг новостей. Сделал прототипы в Figma, написал ТЗ, собрал BPMN продукта и UML парсера.

## Стек

- Backend: Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL
- Парсер: Playwright, BeautifulSoup
- Frontend: React, TypeScript, Vite
- Инфраструктура: Docker Compose, Render (Blueprint)

## Локальный запуск

```bash
docker compose up --build
```

Сервисы:

- frontend: http://localhost:5173
- backend: http://localhost:8000
- postgres: localhost:5432

Проверка работы: http://localhost:8000/health/

API событий: http://localhost:8000/api/v1/events/?impact=HIGH,MEDIUM&limit=20

## Парсер

Запуск парсера на базе PostgreSQL из Docker:

```bash
docker compose --profile jobs run --rm parser
```

Парсер использует Playwright Chromium внутри образа бэкенда.

## Переменные окружения

Backend:

```
DATABASE_URL=postgresql+psycopg://trader:trader@postgres:5432/trader_mini
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
TELEGRAM_BOT_TOKEN=<token from BotFather>
TELEGRAM_WEBAPP_URL=http://localhost:5173
```

Аргумент сборки фронтенда:

```
VITE_API_BASE_URL=http://localhost:8000
```

В продакшене для Telegram и фронтенд, и бэкенд должны работать по публичным HTTPS-адресам.

## Деплой на Render

В репозитории есть `render.yaml` для Render Blueprint:

- Postgres: `trader-mini-db`
- Backend: `trader-mini-backend`
- Frontend: `trader-mini-frontend`
- Cron: `trader-mini-parser`

После деплоя проверьте домены сервисов. Если Render их поменяет, обновите:

- `CORS_ORIGINS` у бэкенда
- `VITE_API_BASE_URL` у фронтенда

Cron-задача запускает парсер каждые 3 часа (`0 */3 * * *`):

```bash
python -m app.jobs.parse_forexfactory --browser --url https://www.forexfactory.com/calendar?week=this --impact HIGH --impact MEDIUM --impact LOW --prune-source
```

Эндпоинты настроек проверяют initData Telegram Mini App. Без `TELEGRAM_BOT_TOKEN` на бэкенде публичные события работают, но `/api/v1/me/settings` отключён.

Чтобы /start присылал кнопку «Open Trader App», задайте на бэкенде:

```
TELEGRAM_BOT_TOKEN=<token from BotFather>
TELEGRAM_WEBAPP_URL=https://trader-mini-frontend.onrender.com
```

И один раз зарегистрируйте вебхук:

```
https://api.telegram.org/bot<TELEGRAM_BOT_TOKEN>/setWebhook?url=https://trader-mini-backend.onrender.com/api/v1/telegram/webhook
```

Примеры конфигов для продакшена:

- `backend/.env.production.example`
- `frontend/.env.production.example`
- `.env.example`

Реальные секреты в репозиторий не коммитить.
