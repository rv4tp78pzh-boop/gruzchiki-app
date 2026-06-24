import hashlib
from datetime import datetime, timezone

from sqlalchemy import select

from app.config import settings
from app.models import GatewayPayment, GatewayPaymentState, Order, PaymentProvider, Transaction, TransactionType

ERR_SUCCESS = 0
ERR_SIGN_FAILED = -1
ERR_INCORRECT_AMOUNT = -2
ERR_ALREADY_PAID = -4
ERR_ORDER_NOT_FOUND = -5
ERR_TRANSACTION_NOT_FOUND = -6
ERR_TRANSACTION_CANCELLED = -9


def _verify_prepare_sign(data: dict) -> bool:
    raw = (
        f"{data['click_trans_id']}{data['service_id']}{settings.click_secret_key}"
        f"{data['merchant_trans_id']}{data['amount']}{data['action']}{data['sign_time']}"
    )
    return hashlib.md5(raw.encode()).hexdigest() == data.get("sign_string")


def _verify_complete_sign(data: dict) -> bool:
    raw = (
        f"{data['click_trans_id']}{data['service_id']}{settings.click_secret_key}"
        f"{data['merchant_trans_id']}{data.get('merchant_prepare_id', '')}"
        f"{data['amount']}{data['action']}{data['sign_time']}"
    )
    return hashlib.md5(raw.encode()).hexdigest() == data.get("sign_string")


async def prepare(session, data: dict) -> dict:
    if not _verify_prepare_sign(data):
        return {"error": ERR_SIGN_FAILED, "error_note": "Неверная подпись"}

    order = await session.get(Order, int(data["merchant_trans_id"]))
    if order is None:
        return {"error": ERR_ORDER_NOT_FOUND, "error_note": "Заказ не найден"}

    if round(float(data["amount"]), 2) != round(float(order.price), 2):
        return {"error": ERR_INCORRECT_AMOUNT, "error_note": "Неверная сумма"}

    payment = GatewayPayment(
        order_id=order.id,
        provider=PaymentProvider.click,
        provider_transaction_id=str(data["click_trans_id"]),
        amount=order.price,
        state=GatewayPaymentState.created.value,
    )
    session.add(payment)
    await session.commit()

    return {
        "click_trans_id": data["click_trans_id"],
        "merchant_trans_id": data["merchant_trans_id"],
        "merchant_prepare_id": payment.id,
        "error": ERR_SUCCESS,
        "error_note": "OK",
    }


async def complete(session, data: dict) -> dict:
    if not _verify_complete_sign(data):
        return {"error": ERR_SIGN_FAILED, "error_note": "Неверная подпись"}

    stmt = select(GatewayPayment).where(GatewayPayment.provider_transaction_id == str(data["click_trans_id"]))
    payment = (await session.execute(stmt)).scalar_one_or_none()
    if payment is None:
        return {"error": ERR_TRANSACTION_NOT_FOUND, "error_note": "Транзакция не найдена"}

    if payment.state == GatewayPaymentState.cancelled_before_perform.value:
        return {"error": ERR_TRANSACTION_CANCELLED, "error_note": "Транзакция отменена"}

    if int(data.get("error", 0)) < 0:
        payment.state = GatewayPaymentState.cancelled_before_perform.value
        payment.cancelled_at = datetime.now(timezone.utc)
        await session.commit()
        return {
            "click_trans_id": data["click_trans_id"],
            "merchant_trans_id": data["merchant_trans_id"],
            "merchant_confirm_id": payment.id,
            "error": ERR_SUCCESS,
            "error_note": "OK",
        }

    if payment.state == GatewayPaymentState.performed.value:
        return {"error": ERR_ALREADY_PAID, "error_note": "Уже оплачено"}

    payment.state = GatewayPaymentState.performed.value
    payment.performed_at = datetime.now(timezone.utc)
    session.add(Transaction(order_id=payment.order_id, amount=payment.amount, type=TransactionType.payment))
    await session.commit()

    return {
        "click_trans_id": data["click_trans_id"],
        "merchant_trans_id": data["merchant_trans_id"],
        "merchant_confirm_id": payment.id,
        "error": ERR_SUCCESS,
        "error_note": "OK",
    }
