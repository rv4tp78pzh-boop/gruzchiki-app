from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    WebAppInfo,
)

from config import settings

BTN_ONLINE = "🟢 Выйти на смену"
BTN_OFFLINE = "🔴 Завершить смену"
BTN_EARNINGS = "💰 Мой заработок"
BTN_MY_ORDERS = "📦 Мои заказы"
BTN_I_AM_CLIENT = "📦 Я клиент — хочу заказать грузчиков"
BTN_I_AM_EXECUTOR = "🚚 Я грузчик — хочу работать"
BTN_OPEN_APP = "🛒 Открыть приложение"


def role_choice_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_I_AM_CLIENT)], [KeyboardButton(text=BTN_I_AM_EXECUTOR)]],
        resize_keyboard=True,
    )


def client_webapp_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_OPEN_APP, web_app=WebAppInfo(url=settings.miniapp_url))]],
        resize_keyboard=True,
    )


def request_phone_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Отправить номер телефона", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def request_photo_skip_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Пропустить")]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_menu_kb(is_active: bool) -> ReplyKeyboardMarkup:
    toggle = BTN_OFFLINE if is_active else BTN_ONLINE
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=toggle)], [KeyboardButton(text=BTN_MY_ORDERS), KeyboardButton(text=BTN_EARNINGS)]],
        resize_keyboard=True,
    )


def offer_kb(offer_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Принять", callback_data=f"offer_accept:{offer_id}"),
                InlineKeyboardButton(text="❌ Отклонить", callback_data=f"offer_decline:{offer_id}"),
            ]
        ]
    )


def order_progress_kb(order_id: int, stage: str) -> InlineKeyboardMarkup:
    buttons = {
        "accepted": [("🚗 Еду", f"order_status:{order_id}:in_progress")],
        "in_progress": [
            ("📍 На месте", f"order_status:{order_id}:on_site"),
            ("✅ Завершено", f"order_status:{order_id}:done"),
        ],
        "on_site": [("✅ Завершено", f"order_status:{order_id}:done")],
    }.get(stage, [])
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=cb)] for t, cb in buttons])
