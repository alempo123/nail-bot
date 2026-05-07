from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime

from database import (
    get_client_by_telegram_id, get_or_create_client,
    get_client_appointments, get_services, add_review, update_client
)
from keyboards import services_keyboard, rating_keyboard, main_menu_client

router = Router()


class ReviewState(StatesGroup):
    choosing_appointment = State()
    leaving_text = State()


class ProfileState(StatesGroup):
    editing_name = State()
    editing_phone = State()


# ── ПРОФИЛЬ ──────────────────────────────────────────────

@router.message(F.text == "👤 Мой профиль")
async def my_profile(message: Message):
    client = await get_client_by_telegram_id(message.from_user.id)

    if not client:
        client = await get_or_create_client(
            telegram_id=message.from_user.id,
            name=message.from_user.full_name
        )

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Изменить имя", callback_data="edit_name")],
        [InlineKeyboardButton(text="📞 Изменить телефон", callback_data="edit_phone")],
    ])

    text = (
        f"👤 <b>Ваш профиль:</b>\n\n"
        f"Имя: {client['name']}\n"
        f"Телефон: {client.get('phone') or 'не указан'}\n"
    )
    await message.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "edit_name")
async def edit_name(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите ваше имя:")
    await state.set_state(ProfileState.editing_name)


@router.message(ProfileState.editing_name)
async def save_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    client = await get_client_by_telegram_id(message.from_user.id)
    await update_client(message.from_user.id, message.text, client.get("phone"))
    await message.answer("✅ Имя обновлено!", reply_markup=main_menu_client())
    await state.clear()


@router.callback_query(F.data == "edit_phone")
async def edit_phone(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите ваш номер телефона:")
    await state.set_state(ProfileState.editing_phone)


@router.message(ProfileState.editing_phone)
async def save_phone(message: Message, state: FSMContext):
    client = await get_client_by_telegram_id(message.from_user.id)
    await update_client(message.from_user.id, client["name"], message.text)
    await message.answer("✅ Телефон обновлён!", reply_markup=main_menu_client())
    await state.clear()


# ── УСЛУГИ И ЦЕНЫ ────────────────────────────────────────

@router.message(F.text == "💅 Услуги и цены")
async def show_services(message: Message):
    services = await get_services()
    if not services:
        await message.answer("Услуги пока не добавлены.")
        return

    text = "💅 <b>Наши услуги:</b>\n\n"
    for s in services:
        text += f"▪️ <b>{s['name']}</b> — {s['price']}₽ ({s['duration']} мин)\n"

    text += "\nДля записи нажмите '📅 Записаться'"
    await message.answer(text, parse_mode="HTML")


# ── ОТЗЫВЫ ───────────────────────────────────────────────

@router.message(F.text == "⭐ Оставить отзыв")
async def leave_review(message: Message, state: FSMContext):
    client = await get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("Сначала запишитесь к мастеру 😊")
        return

    appointments = await get_client_appointments(client["id"], upcoming=False)
    if not appointments:
        await message.answer("У вас пока нет завершённых визитов для оценки.")
        return

    # Берём последний визит
    last_appt = appointments[-1]
    await state.update_data(
        client_id=client["id"],
        appointment_id=last_appt["id"],
        service_name=last_appt["service_name"]
    )

    date_fmt = datetime.strptime(last_appt["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
    await message.answer(
        f"⭐ <b>Оцените визит:</b>\n"
        f"{last_appt['service_name']} — {date_fmt}\n\n"
        f"Выберите оценку:",
        reply_markup=rating_keyboard(last_appt["id"]),
        parse_mode="HTML"
    )
    await state.set_state(ReviewState.choosing_appointment)


@router.callback_query(ReviewState.choosing_appointment, F.data.startswith("review_rating_"))
async def rating_chosen(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    rating = int(parts[-1])
    await state.update_data(rating=rating)

    stars = "⭐" * rating
    await callback.message.edit_text(
        f"Оценка: {stars}\n\nНапишите отзыв (или отправьте '-' чтобы пропустить):"
    )
    await state.set_state(ReviewState.leaving_text)


@router.message(ReviewState.leaving_text)
async def review_text(message: Message, state: FSMContext):
    data = await state.get_data()
    text = None if message.text == "-" else message.text

    await add_review(
        client_id=data["client_id"],
        appointment_id=data["appointment_id"],
        rating=data["rating"],
        text=text
    )

    stars = "⭐" * data["rating"]
    await message.answer(
        f"✅ Спасибо за отзыв! {stars}\n\nВаше мнение очень важно для нас 💅",
        reply_markup=main_menu_client()
    )
    await state.clear()
