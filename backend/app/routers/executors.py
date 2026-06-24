from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import verify_internal
from app.database import get_db
from app.models import Executor, Order, Transaction
from app.schemas import (
    EarningsOut,
    ExecutorOut,
    ExecutorRegisterIn,
    ExecutorStatusIn,
    OfferRespondIn,
    OrderOut,
)
from app.services import matching

router = APIRouter(prefix="/executors", tags=["executors"], dependencies=[Depends(verify_internal)])


@router.post("", response_model=ExecutorOut)
async def register_executor(payload: ExecutorRegisterIn, db: AsyncSession = Depends(get_db)):
    stmt = select(Executor).where(Executor.tg_id == payload.tg_id)
    executor = (await db.execute(stmt)).scalar_one_or_none()
    if executor is None:
        executor = Executor(
            tg_id=payload.tg_id, name=payload.name, phone=payload.phone, photo_file_id=payload.photo_file_id
        )
        db.add(executor)
    else:
        executor.name = payload.name
        executor.phone = payload.phone
        executor.photo_file_id = payload.photo_file_id
    await db.commit()
    await db.refresh(executor)
    return executor


@router.get("/{tg_id}", response_model=ExecutorOut)
async def get_executor(tg_id: int, db: AsyncSession = Depends(get_db)):
    stmt = select(Executor).where(Executor.tg_id == tg_id)
    executor = (await db.execute(stmt)).scalar_one_or_none()
    if executor is None:
        raise HTTPException(404, "Исполнитель не найден")
    return executor


@router.patch("/{tg_id}/status", response_model=ExecutorOut)
async def set_status(tg_id: int, payload: ExecutorStatusIn, db: AsyncSession = Depends(get_db)):
    stmt = select(Executor).where(Executor.tg_id == tg_id)
    executor = (await db.execute(stmt)).scalar_one_or_none()
    if executor is None:
        raise HTTPException(404, "Исполнитель не найден")
    executor.is_active = payload.is_active
    await db.commit()
    await db.refresh(executor)
    return executor


@router.patch("/{tg_id}/verify", response_model=ExecutorOut)
async def verify_executor(tg_id: int, db: AsyncSession = Depends(get_db)):
    """MVP: ручная верификация исполнителя администратором (без отдельной auth-схемы)."""
    stmt = select(Executor).where(Executor.tg_id == tg_id)
    executor = (await db.execute(stmt)).scalar_one_or_none()
    if executor is None:
        raise HTTPException(404, "Исполнитель не найден")
    executor.is_verified = True
    await db.commit()
    await db.refresh(executor)
    return executor


@router.post("/offers/{offer_id}/respond")
async def respond_offer(offer_id: int, payload: OfferRespondIn):
    try:
        result = await matching.respond_to_offer(offer_id, payload.executor_tg_id, payload.response)
    except LookupError as e:
        raise HTTPException(404, str(e))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))
    return result


@router.get("/{tg_id}/orders", response_model=list[OrderOut])
async def executor_orders(tg_id: int, db: AsyncSession = Depends(get_db)):
    executor_stmt = select(Executor).where(Executor.tg_id == tg_id)
    executor = (await db.execute(executor_stmt)).scalar_one_or_none()
    if executor is None:
        return []
    stmt = select(Order).where(Order.executor_id == executor.id).order_by(Order.created_at.desc())
    return list((await db.execute(stmt)).scalars().all())


@router.get("/{tg_id}/earnings", response_model=EarningsOut)
async def executor_earnings(tg_id: int, db: AsyncSession = Depends(get_db)):
    executor_stmt = select(Executor).where(Executor.tg_id == tg_id)
    executor = (await db.execute(executor_stmt)).scalar_one_or_none()
    if executor is None:
        raise HTTPException(404, "Исполнитель не найден")
    tx_stmt = (
        select(Transaction)
        .where(Transaction.executor_id == executor.id)
        .order_by(Transaction.created_at.desc())
        .limit(50)
    )
    transactions = list((await db.execute(tx_stmt)).scalars().all())
    return EarningsOut(balance=float(executor.balance), transactions=transactions)
