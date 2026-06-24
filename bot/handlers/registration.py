from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

import api_client
from keyboards import (
    BTN_I_AM_CLIENT,
    BTN_I_AM_EXECUTOR,
    client_webapp_kb,
    main_menu_kb,
    request_phone_kb,
    request_photo_skip_kb,
    role_choice_kb,
)
from states import RegistrationStates

router = Router(name="registration")


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    executor = await api_client.get_executor(message.from_user.id)
    if executor is not None:
        await state.clear()
        await message.answer(
            f"Привет, {executor['name']}! Вы уже зарегистрированы как грузчик.\n"
            f"Статус верификации: {'✅ подтверждён' if executor['is_verified'] else '⏳ ожидает проверки'}.",
            reply_markup=main_menu_kb(executor["is_active"]),
        )
        return

    await state.clear()
    await message.answer(
        "👋 Добро пожаловать в «Грузчики Ташкента»!\n\nВыберите, кто вы:",
        reply_markup=role_choice_kb(),
    )


@router.message(F.text == BTN_I_AM_CLIENT)
async def choose_client(message: Message) -> None:
    await message.answer(
        "Откройте приложение, чтобы заказать грузчиков 👇",
        reply_markup=client_webapp_kb(),
    )


@router.message(F.text == BTN_I_AM_EXECUTOR)
async def choose_executor(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.waiting_name)
    await message.answer("Для регистрации укажите, пожалуйста, ваше имя и фамилию.")


@router.message(RegistrationStates.waiting_name)
async def process_name(message: Message, state: FSMContext) -> None:
    if not message.text or len(message.text.strip()) < 2:
        await message.answer("Пожалуйста, введите корректное имя.")
        return
    await state.update_data(name=message.text.strip())
    await state.set_state(RegistrationStates.waiting_phone)
    await message.answer("Отлично! Теперь отправьте ваш номер телефона.", reply_markup=request_phone_kb())


@router.message(RegistrationStates.waiting_phone, F.contact)
async def process_phone(message: Message, state: FSMContext) -> None:
    await state.update_data(phone=message.contact.phone_number)
    await state.set_state(RegistrationStates.waiting_photo)
    await message.answer(
        "Спасибо! Пришлите, пожалуйста, своё фото для профиля (или нажмите «Пропустить»).",
        reply_markup=request_photo_skip_kb(),
    )


@router.message(RegistrationStates.waiting_phone)
async def process_phone_invalid(message: Message) -> None:
    await message.answer("Пожалуйста, воспользуйтесь кнопкой ниже, чтобы отправить номер телефона.")


@router.message(RegistrationStates.waiting_photo, F.photo)
async def process_photo(message: Message, state: FSMContext) -> None:
    photo_file_id = message.photo[-1].file_id
    await _finish_registration(message, state, photo_file_id)


@router.message(RegistrationStates.waiting_photo, F.text == "Пропустить")
async def process_photo_skip(message: Message, state: FSMContext) -> None:
    await _finish_registration(message, state, None)


async def _finish_registration(message: Message, state: FSMContext, photo_file_id: str | None) -> None:
    data = await state.get_data()
    executor = await api_client.register_executor(
        tg_id=message.from_user.id, name=data["name"], phone=data["phone"], photo_file_id=photo_file_id
    )
    await state.clear()
    await message.answer(
        "✅ Регистрация завершена! Ваш профиль отправлен на проверку модератору.\n"
        "Как только аккаунт подтвердят, вы сможете выходить на смену и получать заказы.",
        reply_markup=main_menu_kb(executor["is_active"]),
    )
