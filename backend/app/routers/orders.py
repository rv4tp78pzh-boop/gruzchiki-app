import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import verified_tg_id, verify_internal
from app.database import get_db
from app.models import Executor, Order, OrderStatus, Transaction, TransactionType, User
from app.redis_client import publish_event
from app.schemas import (
    OrderCreateIn,
    OrderOut,
    OrderStatusUpdateIn,
    PriceCalcIn,
    PriceCalcOut,
)
from app.services import matching
from app.services.pricing import calculate_price

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/price", response_model=PriceCalcOut)
async def calc_price(payload: PriceCalcIn):
    try:
        return calculate_price(
            payload.service_type,
            payload.workers_count,
            payload.hours,
            payload.extra_transport,
            payload.extra_rohlya,
            payload.extra_telezhka,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("", response_model=OrderOut)
async def create_order(
    payload: OrderCreateIn, db: AsyncSession = Depends(get_db), tg_id: int | None = Depends(verified_tg_id)
):
    if tg_id is not None and tg_id != payload.tg_id:
        raise HTTPException(401, "tg_id не совпадает с данными авторизации Telegram")

    user_stmt = select(User).where(User.tg_id == payload.tg_id)
    user = (await db.execute(user_stmt)).scalar_one_or_none()
    if user is None:
        user = User(tg_id=payload.tg_id, name=payload.client_name, phone=payload.client_phone)
        db.add(user)
        await db.flush()

    try:
        price = calculate_price(
            payload.service_type,
            payload.workers_count,
            payload.hours,
            payload.extra_transport,
            payload.extra_rohlya,
            payload.extra_telezhka,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

    order = Order(
        client_id=user.id,
        from_address=payload.from_address,
        to_address=payload.to_address,
        from_lat=payload.from_lat,
        from_lon=payload.from_lon,
        to_lat=payload.to_lat,
        to_lon=payload.to_lon,
        service_type=payload.service_type,
        workers_count=payload.workers_count,
        hours=payload.hours,
        extra_transport=payload.extra_transport,
        extra_rohlya=payload.extra_rohlya,
        extra_telezhka=payload.extra_telezhka,
        comment=payload.comment,
        scheduled_at=payload.scheduled_at,
        status=OrderStatus.new,
        price=price.total,
        commission=price.commission,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)

    asyncio.create_task(matching.start_matching(order.id))

    return order


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(order_id: int, db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    return order


@router.get("", response_model=list[OrderOut])
async def list_orders(tg_id: int, db: AsyncSession = Depends(get_db), verified: int | None = Depends(verified_tg_id)):
    if verified is not None and verified != tg_id:
        raise HTTPException(401, "tg_id не совпадает с данными авторизации Telegram")

    user_stmt = select(User).where(User.tg_id == tg_id)
    user = (await db.execute(user_stmt)).scalar_one_or_none()
    if user is None:
        return []
    stmt = select(Order).where(Order.client_id == user.id).order_by(Order.created_at.desc())
    return list((await db.execute(stmt)).scalars().all())


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(
    order_id: int, tg_id: int, db: AsyncSession = Depends(get_db), verified: int | None = Depends(verified_tg_id)
):
    if verified is not None and verified != tg_id:
        raise HTTPException(401, "tg_id не совпадает с данными авторизации Telegram")

    order = await db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Заказ не найден")

    client = await db.get(User, order.client_id)
    if client is None or client.tg_id != tg_id:
        raise HTTPException(403, "Это не ваш заказ")

    if order.status in (OrderStatus.done, OrderStatus.cancelled):
        raise HTTPException(400, "Заказ нельзя отменить в текущем статусе")
    order.status = OrderStatus.cancelled
    await db.commit()
    await db.refresh(order)
    return order


@router.post("/{order_id}/rematch", response_model=OrderOut, dependencies=[Depends(verify_internal)])
async def rematch_order(order_id: int, db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Заказ не найден")
    if order.status != OrderStatus.new:
        raise HTTPException(400, "Повторный поиск возможен только для заказов в статусе 'new'")
    asyncio.create_task(matching.start_matching(order.id))
    return order


@router.patch("/{order_id}/status", response_model=OrderOut, dependencies=[Depends(verify_internal)])
async def update_order_status(order_id: int, payload: OrderStatusUpdateIn, db: AsyncSession = Depends(get_db)):
    order = await db.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "Заказ не найден")

    executor = await db.get(Executor, order.executor_id) if order.executor_id else None
    if executor is None or executor.tg_id != payload.executor_tg_id:
        raise HTTPException(403, "Заказ не назначен этому исполнителю")

    allowed_transitions = {
        OrderStatus.accepted: {"in_progress"},
        OrderStatus.in_progress: {"on_site", "done"},
    }
    allowed = allowed_transitions.get(order.status, set())
    if payload.status not in allowed:
        raise HTTPException(400, f"Переход '{payload.status}' недопустим из статуса '{order.status.value}'")

    if payload.status == "in_progress":
        order.status = OrderStatus.in_progress
    elif payload.status == "on_site":
        pass  # промежуточный статус, не меняет order.status, только уведомление клиенту
    elif payload.status == "done":
        order.status = OrderStatus.done
        db.add(
            Transaction(
                executor_id=executor.id,
                order_id=order.id,
                amount=float(order.price) - float(order.commission),
                type=TransactionType.payout,
            )
        )
        db.add(Transaction(executor_id=executor.id, order_id=order.id, amount=order.commission, type=TransactionType.commission))
        executor.balance = float(executor.balance) + (float(order.price) - float(order.commission))

    await db.commit()
    await db.refresh(order)

    client_stmt = select(User).where(User.id == order.client_id)
    client = (await db.execute(client_stmt)).scalar_one_or_none()
    if client is not None:
        await publish_event(
            "client:notify",
            {"type": f"order_{payload.status}", "order_id": order.id, "client_tg_id": client.tg_id},
        )

    return order
