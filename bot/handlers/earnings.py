from aiogram import F, Router
from aiogram.types import Message

import api_client
from keyboards import BTN_EARNINGS

router = Router(name="earnings")

TYPE_LABELS = {
    "payout": "💵 Выплата за заказ",
    "commission": "📉 Комиссия платформы",
    "payment": "💳 Оплата клиента",
    "refund": "↩️ Возврат",
}


@router.message(F.text == BTN_EARNINGS)
async def show_earnings(message: Message) -> None:
    data = await api_client.get_earnings(message.from_user.id)
    lines = [f"💰 Ваш баланс: <b>{data['balance']:,.0f} UZS</b>\n", "Последние операции:"]
    for tx in data["transactions"][:10]:
        sign = "+" if tx["amount"] >= 0 else ""
        label = TYPE_LABELS.get(tx["type"], tx["type"])
        lines.append(f"{label}: {sign}{tx['amount']:,.0f} UZS")
    if not data["transactions"]:
        lines.append("Пока нет операций.")
    await message.answer("\n".join(lines))
