import hashlib
import hmac
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException

from app.config import settings


def _verify_init_data(init_data: str, bot_token: str) -> dict:
    """Проверка подписи Telegram WebApp.initData (HMAC-SHA256), см. core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app."""
    pairs = dict(parse_qsl(init_data, strict_parsing=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise ValueError("Отсутствует hash в initData")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        raise ValueError("Неверная подпись initData")

    return dict(pairs)


async def verify_internal(x_internal_key: str | None = Header(default=None)) -> None:
    """Server-to-server проверка для эндпоинтов, которые должен вызывать только бот
    (регистрация/статус исполнителя, ответ на оффер, обновление статуса заказа).
    Если INTERNAL_API_KEY не задан — пропускаем проверку (dev-режим)."""
    if not settings.internal_api_key:
        return
    if x_internal_key != settings.internal_api_key:
        raise HTTPException(403, "Неверный internal API key")


async def verified_tg_id(x_telegram_init_data: str | None = Header(default=None)) -> int | None:
    """Возвращает проверенный tg_id из заголовка, либо None если заголовок не передан (dev-режим без BOT_TOKEN)."""
    if x_telegram_init_data is None:
        return None
    if not settings.bot_token:
        return None
    try:
        pairs = _verify_init_data(x_telegram_init_data, settings.bot_token)
    except ValueError as e:
        raise HTTPException(401, str(e))

    import json

    user = json.loads(pairs.get("user", "{}"))
    return user.get("id")
