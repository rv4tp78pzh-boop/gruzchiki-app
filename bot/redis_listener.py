import json
import logging
from datetime import datetime

from aiogram import Bot
from redis.asyncio import from_url

from config import settings
from keyboards import offer_kb

logger = logging.getLogger("redis_listener")


def _fmt_dt(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso).strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return iso


async def listen_offers(bot: Bot) -> None:
    redis = from_url(settings.redis_url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe("bot:offers")

    async for message in pubsub.listen():
        if message["type"] != "message":
            continue
        try:
            data = json.loads(message["data"])
        except json.JSONDecodeError:
            continue

        event_type = data.get("type")
        try:
            if event_type == "new_offer":
                text = (
                    f"🆕 <b>Новый заказ #{data['order_id']}</b>\n\n"
                    f"📍 Откуда: {data['from_address']}\n"
                    f"🏁 Куда: {data['to_address']}\n"
                    f"👷 Грузчиков: {data['workers_count']}\n"
                    f"🕐 Когда: {_fmt_dt(data['scheduled_at'])}\n"
                    f"💵 Ваш доход: {data['executor_payout']:,.0f} UZS\n\n"
                    f"У вас есть 3 минуты, чтобы принять заказ."
                )
                await bot.send_message(
                    data["executor_tg_id"], text, reply_markup=offer_kb(data["offer_id"])
                )
            elif event_type == "offer_taken":
                await bot.send_message(
                    data["executor_tg_id"],
                    f"⏱ Заказ #{data['order_id']} уже принят другим исполнителем.",
                )
        except Exception:
            logger.exception("Ошибка обработки события %s", data)


CLIENT_MESSAGES = {
    "no_executors": lambda d: (
        f"😔 Пока не нашли свободных грузчиков для заказа #{d['order_id']}.\n"
        f"Мы продолжаем поиск — попробуйте изменить параметры заказа или подождать."
    ),
    "accepted": lambda d: (
        f"✅ Заказ #{d['order_id']} принят!\n"
        f"Исполнитель: {d['executor_name']}\n"
        f"Телефон: {d.get('executor_phone') or 'не указан'}"
    ),
    "order_in_progress": lambda d: f"🚗 Грузчик выехал к вам по заказу #{d['order_id']}.",
    "order_on_site": lambda d: f"📍 Грузчик на месте по заказу #{d['order_id']}.",
    "order_done": lambda d: f"🏁 Заказ #{d['order_id']} завершён. Спасибо, что выбрали нас!",
}


async def listen_client_notify(bot: Bot) -> None:
    redis = from_url(settings.redis_url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe("client:notify")

    async for message in pubsub.listen():
        if message["type"] != "message":
            continue
        try:
            data = json.loads(message["data"])
        except json.JSONDecodeError:
            continue

        client_tg_id = data.get("client_tg_id")
        builder = CLIENT_MESSAGES.get(data.get("type"))
        if not client_tg_id or builder is None:
            continue
        try:
            await bot.send_message(client_tg_id, builder(data))
        except Exception:
            logger.exception("Ошибка обработки клиентского события %s", data)
