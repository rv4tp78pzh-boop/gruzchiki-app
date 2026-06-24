# Грузчики Ташкент — агрегатор грузчиков

Монорепозиторий из трёх частей:

- **backend/** — FastAPI + SQLAlchemy (async) + PostgreSQL + Redis + Alembic
- **bot/** — Telegram-бот для исполнителей (aiogram 3, FSM)
- **miniapp/** — Telegram Mini App для клиентов (React + Vite + Tailwind)

## Архитектура матчинга

1. Клиент создаёт заказ через Mini App → `POST /orders`.
2. Backend рассчитывает цену (`services/pricing.py`) и запускает матчинг (`services/matching.py`):
   находит топ-5 свободных верифицированных исполнителей и создаёт `order_offers`.
3. Backend публикует событие в Redis (канал `bot:offers`) → бот рассылает исполнителям
   оффер с кнопками «Принять» / «Отклонить».
4. Первый принявший получает заказ (`PATCH` через `/executors/offers/{id}/respond`),
   остальным офферам приходит отмена. Если никто не ответил за 3 минуты — заказ
   возвращается в статус `new`, клиента можно уведомить через канал `client:notify`.
5. Исполнитель ведёт заказ через бота: Еду → На месте → Завершено
   (`PATCH /orders/{id}/status`), при завершении начисляется выплата на баланс.

## Быстрый старт (Docker)

```bash
cp backend/.env.example backend/.env
cp bot/.env.example bot/.env
# впишите BOT_TOKEN, PAYME_KEY, CLICK_SECRET_KEY и т.д.

docker compose up --build
```

Backend будет доступен на `http://localhost:8000` (Swagger: `/docs`),
миграции Alembic применяются автоматически при старте контейнера backend.

## Mini App (локально, отдельно от docker-compose)

```bash
cd miniapp
cp .env.example .env   # впишите VITE_YANDEX_MAPS_API_KEY
npm install
npm run dev
```

Mini App нужно открыть внутри Telegram (через `WebApp` кнопку бота), иначе
`Telegram.WebApp.initData` будет пустым и авторизация не сработает.

## Переменные окружения

См. `backend/.env.example` и `bot/.env.example`. Ключевые:

- `BOT_TOKEN` — токен бота из @BotFather
- `PAYME_KEY` / `CLICK_SECRET_KEY` — секреты платёжных провайдеров
- `OFFER_TIMEOUT_SECONDS` — таймаут оффера исполнителю (по умолчанию 180с)
- `COMMISSION_RATE` — комиссия платформы (по умолчанию 0.15)
- `INTERNAL_API_KEY` — общий секрет между `backend` и `bot` для server-to-server
  эндпоинтов исполнителя (`/executors/*`, `PATCH /orders/{id}/status`, `/rematch`);
  должен совпадать в `backend/.env` и `bot/.env`. Пусто — проверка отключена (dev).
- `MINIAPP_URL` (только в `bot/.env`) — HTTPS-адрес собранного Mini App,
  используется для кнопки `WebApp` в боте (для клиента)

## Миграции

```bash
cd backend
alembic upgrade head        # применить миграции
alembic revision --autogenerate -m "описание"   # создать новую миграцию
```
