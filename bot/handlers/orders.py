from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

import api_client
from keyboards import BTN_MY_ORDERS, BTN_OFFLINE, BTN_ONLINE, main_menu_kb, order_progress_kb

router = Router(name="orders")

STATUS_LABELS = {
    "new": "🆕 Новый",
    "matching": "🔎 Ищем грузчиков",
    "accepted": "✅ Принят",
    "in_progress": "🚗 В пути",
    "done": "🏁 Завершён",
    "cancelled": "🚫 Отменён",
}


@router.message(F.text.in_({BTN_ONLINE, BTN_OFFLINE}))
async def toggle_status(message: Message) -> None:
    executor = await api_client.get_executor(message.from_user.id)
    if executor is None:
        await message.answer("Вы ещё не зарегистрированы. Отправьте /start.")
        return
    if not executor["is_verified"]:
        await message.answer("Ваш профиль пока не подтверждён модератором. Попробуйте позже.")
        return

    new_active = message.text == BTN_ONLINE
    executor = await api_client.set_executor_status(message.from_user.id, new_active)
    if new_active:
        await message.answer("🟢 Вы вышли на смену. Ждите предложения заказов!", reply_markup=main_menu_kb(True))
    else:
        await message.answer("🔴 Смена завершена. Хорошего отдыха!", reply_markup=main_menu_kb(False))


@router.message(F.text == BTN_MY_ORDERS)
async def my_orders(message: Message) -> None:
    orders = await api_client.get_executor_orders(message.from_user.id)
    active = [o for o in orders if o["status"] in ("accepted", "in_progress")]
    if not active:
        await message.answer("У вас пока нет активных заказов.")
        return
    for order in active:
        text = (
            f"📦 Заказ #{order['id']} — {STATUS_LABELS.get(order['status'], order['status'])}\n"
            f"📍 {order['from_address']} → {order['to_address']}\n"
            f"👷 Грузчиков: {order['workers_count']}"
        )
        await message.answer(text, reply_markup=order_progress_kb(order["id"], order["status"]))


@router.callback_query(F.data.startswith("offer_accept:"))
async def accept_offer_cb(callback: CallbackQuery) -> None:
    offer_id = int(callback.data.split(":")[1])
    result = await api_client.respond_offer(offer_id, callback.from_user.id, "accepted")
    await callback.message.edit_reply_markup(reply_markup=None)

    if result["status"] == "accepted":
        await callback.message.answer(
            "✅ Вы приняли заказ! Когда будете готовы выехать — нажмите «Еду».",
        )
        await callback.answer("Заказ принят")
    elif result["status"] == "too_late":
        await callback.message.answer("😔 Заказ уже принят другим исполнителем.")
        await callback.answer("Поздно")
    else:
        await callback.answer("Вы уже ответили на этот оффер")


@router.callback_query(F.data.startswith("offer_decline:"))
async def decline_offer_cb(callback: CallbackQuery) -> None:
    offer_id = int(callback.data.split(":")[1])
    await api_client.respond_offer(offer_id, callback.from_user.id, "declined")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer("Вы отклонили заказ.")
    await callback.answer()


@router.callback_query(F.data.startswith("order_status:"))
async def order_status_cb(callback: CallbackQuery) -> None:
    _, order_id_str, new_status = callback.data.split(":")
    order_id = int(order_id_str)
    try:
        order = await api_client.update_order_status(order_id, callback.from_user.id, new_status)
    except Exception:
        await callback.answer("Не удалось обновить статус", show_alert=True)
        return

    labels = {"in_progress": "🚗 Вы в пути к клиенту", "on_site": "📍 Вы на месте", "done": "🏁 Заказ завершён"}
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(labels.get(new_status, "Статус обновлён"))

    if new_status == "done":
        await callback.answer("Заказ завершён, выплата зачислена на баланс")
    else:
        stage = "on_site" if new_status == "on_site" else order["status"]
        await callback.message.answer("Следующий шаг:", reply_markup=order_progress_kb(order_id, stage))
        await callback.answer()
