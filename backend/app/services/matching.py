import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.config import settings
from app.database import async_session_factory
from app.models import Executor, Order, OrderOffer, OfferResponse, OrderStatus
from app.redis_client import publish_event

logger = logging.getLogger("matching")

BOT_OFFERS_CHANNEL = "bot:offers"


async def find_top_executors(session, limit: int = settings.offers_per_order) -> list[Executor]:
    """Топ-N свободных верифицированных исполнителей, отсортированных по рейтингу."""
    busy_subq = (
        select(Order.executor_id)
        .where(Order.status.in_([OrderStatus.accepted, OrderStatus.in_progress]))
        .where(Order.executor_id.is_not(None))
    )
    stmt = (
        select(Executor)
        .where(Executor.is_active.is_(True))
        .where(Executor.is_verified.is_(True))
        .where(Executor.id.not_in(busy_subq))
        .order_by(Executor.rating.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def start_matching(order_id: int) -> None:
    """Найти топ-5 исполнителей, разослать офферы, запустить таймаут."""
    async with async_session_factory() as session:
        order = await session.get(Order, order_id)
        if order is None:
            return

        executors = await find_top_executors(session)

        if not executors:
            order.status = OrderStatus.new
            await session.commit()
            await publish_event(
                "client:notify",
                {"type": "no_executors", "order_id": order.id, "client_tg_id": await _client_tg_id(session, order)},
            )
            return

        order.status = OrderStatus.matching
        offers: list[OrderOffer] = []
        for executor in executors:
            offer = OrderOffer(order_id=order.id, executor_id=executor.id, response=OfferResponse.pending)
            session.add(offer)
            offers.append(offer)
        await session.commit()

        for offer, executor in zip(offers, executors):
            await publish_event(
                BOT_OFFERS_CHANNEL,
                {
                    "type": "new_offer",
                    "offer_id": offer.id,
                    "order_id": order.id,
                    "executor_tg_id": executor.tg_id,
                    "from_address": order.from_address,
                    "to_address": order.to_address,
                    "workers_count": order.workers_count,
                    "scheduled_at": order.scheduled_at.isoformat(),
                    "price": float(order.price),
                    "executor_payout": float(order.price) - float(order.commission),
                },
            )

    asyncio.create_task(_timeout_worker(order_id))


async def _timeout_worker(order_id: int) -> None:
    await asyncio.sleep(settings.offer_timeout_seconds)
    async with async_session_factory() as session:
        order = await session.get(Order, order_id)
        if order is None or order.status != OrderStatus.matching:
            return

        stmt = select(OrderOffer).where(
            OrderOffer.order_id == order_id, OrderOffer.response == OfferResponse.pending
        )
        result = await session.execute(stmt)
        for offer in result.scalars().all():
            offer.response = OfferResponse.expired
            offer.responded_at = datetime.now(timezone.utc)

        order.status = OrderStatus.new
        client_tg_id = await _client_tg_id(session, order)
        await session.commit()

    await publish_event("client:notify", {"type": "no_executors", "order_id": order_id, "client_tg_id": client_tg_id})


async def respond_to_offer(offer_id: int, executor_tg_id: int, response: str) -> dict:
    """Обработка ответа исполнителя на оффер (Принять/Отклонить)."""
    if response not in ("accepted", "declined"):
        raise ValueError("response должен быть 'accepted' или 'declined'")

    async with async_session_factory() as session:
        offer = await session.get(OrderOffer, offer_id)
        if offer is None:
            raise LookupError("Оффер не найден")

        executor = await session.get(Executor, offer.executor_id)
        if executor is None or executor.tg_id != executor_tg_id:
            raise PermissionError("Оффер принадлежит другому исполнителю")

        order = await session.get(Order, offer.order_id)
        if order is None:
            raise LookupError("Заказ не найден")

        if offer.response != OfferResponse.pending:
            return {"status": "already_responded"}

        if response == "declined":
            offer.response = OfferResponse.declined
            offer.responded_at = datetime.now(timezone.utc)
            await session.commit()
            return {"status": "declined"}

        # response == "accepted"
        if order.status != OrderStatus.matching:
            offer.response = OfferResponse.expired
            offer.responded_at = datetime.now(timezone.utc)
            await session.commit()
            return {"status": "too_late"}

        offer.response = OfferResponse.accepted
        offer.responded_at = datetime.now(timezone.utc)
        order.status = OrderStatus.accepted
        order.executor_id = executor.id

        other_offers_stmt = select(OrderOffer).where(
            OrderOffer.order_id == order.id,
            OrderOffer.id != offer.id,
            OrderOffer.response == OfferResponse.pending,
        )
        other_offers = list((await session.execute(other_offers_stmt)).scalars().all())
        other_tg_ids = []
        for other in other_offers:
            other.response = OfferResponse.expired
            other.responded_at = datetime.now(timezone.utc)
            other_executor = await session.get(Executor, other.executor_id)
            if other_executor:
                other_tg_ids.append(other_executor.tg_id)

        client_tg_id = await _client_tg_id(session, order)
        await session.commit()

        for tg_id in other_tg_ids:
            await publish_event(BOT_OFFERS_CHANNEL, {"type": "offer_taken", "order_id": order.id, "executor_tg_id": tg_id})

        await publish_event(
            "client:notify",
            {
                "type": "accepted",
                "order_id": order.id,
                "client_tg_id": client_tg_id,
                "executor_name": executor.name,
                "executor_phone": executor.phone,
            },
        )
        return {"status": "accepted"}


async def _client_tg_id(session, order: Order) -> int:
    from app.models import User

    client = await session.get(User, order.client_id)
    return client.tg_id if client else 0
