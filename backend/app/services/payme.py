import base64
import time
from datetime import datetime, timezone

from sqlalchemy import select

from app.config import settings
from app.models import GatewayPayment, GatewayPaymentState, Order, OrderStatus, PaymentProvider, Transaction, TransactionType

# Стандартные коды ошибок протокола Payme Merchant API
ERR_INVALID_AMOUNT = -31001
ERR_ORDER_NOT_FOUND = -31050
ERR_ORDER_NOT_PAYABLE = -31051
ERR_TRANSACTION_NOT_FOUND = -31003
ERR_CANNOT_CANCEL = -31007
ERR_UNAUTHORIZED = -32504


def check_auth(auth_header: str | None) -> bool:
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth_header[len("Basic "):]).decode()
        login, key = decoded.split(":", 1)
    except Exception:
        return False
    return login == "Paycom" and key == settings.payme_key


def _to_tiyin(amount_uzs: float) -> int:
    return int(round(amount_uzs * 100))


async def handle_method(session, method: str, params: dict) -> dict:
    if method == "CheckPerformTransaction":
        return await _check_perform(session, params)
    if method == "CreateTransaction":
        return await _create_transaction(session, params)
    if method == "PerformTransaction":
        return await _perform_transaction(session, params)
    if method == "CancelTransaction":
        return await _cancel_transaction(session, params)
    if method == "CheckTransaction":
        return await _check_transaction(session, params)
    if method == "GetStatement":
        return await _get_statement(session, params)
    return {"error": {"code": -32601, "message": "Метод не найден"}}


async def _get_order(session, account: dict) -> Order | None:
    order_id = account.get("order_id")
    if order_id is None:
        return None
    try:
        order_id = int(order_id)
    except (TypeError, ValueError):
        return None
    return await session.get(Order, order_id)


async def _check_perform(session, params: dict) -> dict:
    order = await _get_order(session, params.get("account", {}))
    if order is None:
        return {"error": {"code": ERR_ORDER_NOT_FOUND, "message": "Заказ не найден"}}
    if order.status == OrderStatus.cancelled:
        return {"error": {"code": ERR_ORDER_NOT_PAYABLE, "message": "Заказ отменён"}}
    if _to_tiyin(float(order.price)) != int(params.get("amount", 0)):
        return {"error": {"code": ERR_INVALID_AMOUNT, "message": "Неверная сумма"}}
    return {"result": {"allow": True}}


async def _create_transaction(session, params: dict) -> dict:
    order = await _get_order(session, params.get("account", {}))
    if order is None:
        return {"error": {"code": ERR_ORDER_NOT_FOUND, "message": "Заказ не найден"}}
    if _to_tiyin(float(order.price)) != int(params.get("amount", 0)):
        return {"error": {"code": ERR_INVALID_AMOUNT, "message": "Неверная сумма"}}

    provider_tx_id = params["id"]
    stmt = select(GatewayPayment).where(GatewayPayment.provider_transaction_id == provider_tx_id)
    payment = (await session.execute(stmt)).scalar_one_or_none()

    if payment is None:
        payment = GatewayPayment(
            order_id=order.id,
            provider=PaymentProvider.payme,
            provider_transaction_id=provider_tx_id,
            amount=order.price,
            state=GatewayPaymentState.created.value,
        )
        session.add(payment)
        await session.commit()

    return {
        "result": {
            "create_time": int(payment.created_at.timestamp() * 1000),
            "transaction": str(payment.id),
            "state": payment.state,
        }
    }


async def _find_payment(session, provider_tx_id: str) -> GatewayPayment | None:
    stmt = select(GatewayPayment).where(GatewayPayment.provider_transaction_id == provider_tx_id)
    return (await session.execute(stmt)).scalar_one_or_none()


async def _perform_transaction(session, params: dict) -> dict:
    payment = await _find_payment(session, params["id"])
    if payment is None:
        return {"error": {"code": ERR_TRANSACTION_NOT_FOUND, "message": "Транзакция не найдена"}}

    if payment.state == GatewayPaymentState.performed.value:
        return {
            "result": {
                "transaction": str(payment.id),
                "perform_time": int(payment.performed_at.timestamp() * 1000),
                "state": payment.state,
            }
        }

    payment.state = GatewayPaymentState.performed.value
    payment.performed_at = datetime.now(timezone.utc)
    session.add(Transaction(order_id=payment.order_id, amount=payment.amount, type=TransactionType.payment))
    await session.commit()

    return {
        "result": {
            "transaction": str(payment.id),
            "perform_time": int(payment.performed_at.timestamp() * 1000),
            "state": payment.state,
        }
    }


async def _cancel_transaction(session, params: dict) -> dict:
    payment = await _find_payment(session, params["id"])
    if payment is None:
        return {"error": {"code": ERR_TRANSACTION_NOT_FOUND, "message": "Транзакция не найдена"}}

    if payment.state == GatewayPaymentState.performed.value:
        payment.state = GatewayPaymentState.cancelled_after_perform.value
        session.add(Transaction(order_id=payment.order_id, amount=-payment.amount, type=TransactionType.refund))
    else:
        payment.state = GatewayPaymentState.cancelled_before_perform.value
    payment.cancelled_at = datetime.now(timezone.utc)
    await session.commit()

    return {
        "result": {
            "transaction": str(payment.id),
            "cancel_time": int(payment.cancelled_at.timestamp() * 1000),
            "state": payment.state,
        }
    }


async def _check_transaction(session, params: dict) -> dict:
    payment = await _find_payment(session, params["id"])
    if payment is None:
        return {"error": {"code": ERR_TRANSACTION_NOT_FOUND, "message": "Транзакция не найдена"}}

    return {
        "result": {
            "create_time": int(payment.created_at.timestamp() * 1000),
            "perform_time": int(payment.performed_at.timestamp() * 1000) if payment.performed_at else 0,
            "cancel_time": int(payment.cancelled_at.timestamp() * 1000) if payment.cancelled_at else 0,
            "transaction": str(payment.id),
            "state": payment.state,
        }
    }


async def _get_statement(session, params: dict) -> dict:
    from_ms, to_ms = params.get("from", 0), params.get("to", int(time.time() * 1000))
    from_dt = datetime.fromtimestamp(from_ms / 1000, tz=timezone.utc)
    to_dt = datetime.fromtimestamp(to_ms / 1000, tz=timezone.utc)
    stmt = select(GatewayPayment).where(
        GatewayPayment.provider == PaymentProvider.payme,
        GatewayPayment.created_at >= from_dt,
        GatewayPayment.created_at <= to_dt,
    )
    payments = (await session.execute(stmt)).scalars().all()
    return {
        "result": {
            "transactions": [
                {
                    "id": p.provider_transaction_id,
                    "transaction": str(p.id),
                    "amount": _to_tiyin(float(p.amount)),
                    "create_time": int(p.created_at.timestamp() * 1000),
                    "perform_time": int(p.performed_at.timestamp() * 1000) if p.performed_at else 0,
                    "cancel_time": int(p.cancelled_at.timestamp() * 1000) if p.cancelled_at else 0,
                    "state": p.state,
                }
                for p in payments
            ]
        }
    }
