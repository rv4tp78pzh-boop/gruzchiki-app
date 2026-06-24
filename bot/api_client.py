import httpx

from config import settings

_client = httpx.AsyncClient(
    base_url=settings.backend_base_url,
    timeout=10.0,
    headers={"X-Internal-Key": settings.internal_api_key} if settings.internal_api_key else {},
)


async def register_executor(tg_id: int, name: str, phone: str, photo_file_id: str | None) -> dict:
    resp = await _client.post(
        "/executors", json={"tg_id": tg_id, "name": name, "phone": phone, "photo_file_id": photo_file_id}
    )
    resp.raise_for_status()
    return resp.json()


async def get_executor(tg_id: int) -> dict | None:
    resp = await _client.get(f"/executors/{tg_id}")
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


async def set_executor_status(tg_id: int, is_active: bool) -> dict:
    resp = await _client.patch(f"/executors/{tg_id}/status", json={"is_active": is_active})
    resp.raise_for_status()
    return resp.json()


async def respond_offer(offer_id: int, executor_tg_id: int, response: str) -> dict:
    resp = await _client.post(
        f"/executors/offers/{offer_id}/respond", json={"executor_tg_id": executor_tg_id, "response": response}
    )
    resp.raise_for_status()
    return resp.json()


async def get_executor_orders(tg_id: int) -> list[dict]:
    resp = await _client.get(f"/executors/{tg_id}/orders")
    resp.raise_for_status()
    return resp.json()


async def get_earnings(tg_id: int) -> dict:
    resp = await _client.get(f"/executors/{tg_id}/earnings")
    resp.raise_for_status()
    return resp.json()


async def update_order_status(order_id: int, executor_tg_id: int, status: str) -> dict:
    resp = await _client.patch(
        f"/orders/{order_id}/status", json={"executor_tg_id": executor_tg_id, "status": status}
    )
    resp.raise_for_status()
    return resp.json()
