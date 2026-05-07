from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import datetime, timedelta

from config import ADMIN_ID, WORK_START, WORK_END, SLOT_DURATION
from database import (
    get_services, get_booked_times, create_appointment,
    get_or_create_client, get_client_by_telegram_id,
    get_client_appointments, cancel_appointment, add_income
)
from keyboards import (
    services_keyboard, dates_keyboard, times_keyboard,
    confirm_keyboard, cancel_appointments_keyboard, main_menu_client
)

router = Router()


class BookingState(StatesGroup):
    choosing_service = State()
    choosing_date = State()
    choosing_time = State()
    confirming = State()
    leaving_note = State()


def generate_time_slots(booked: list):
    slots = []
    now = datetime.now()
    current = datetime.now().replace(hour=WORK_START, minute=0, second=0, microsecond=0)
    end = current.replace(hour=WORK_END, minute=0)

    while current < end:
        t = current.strftime("%H:%M")
        if t not in booked and current > now + timedelta(hours=1):
            slots.append(t)
        current += timedelta(minutes=SLOT_DURATION)
    return slots


@router.message(F.text == "📅 Записаться")
async def start_booking(message: Message, state: FSMContext):
    services = await get_services()
    if not services:
        await message.answer("К сожалению, услуги пока не добавлены. Обратитесь к мастеру.")
        return

    await message.answer(
        "💅 <b>Выберите услугу:</b>",
        reply_markup=services_keyboard(services),
        parse_mode="HTML"
    )
    await state.set_state(BookingState.choosing_service)


@router.callback_query(BookingState.choosing_service, F.data.startswith("book_service_"))
async def service_chosen(callback: CallbackQuery, state: FSMContext):
    service_id = int(callback.data.split("_")[-1])
    services = await get_services()
    service = next((s for s in services if s["id"] == service_id), None)
    if not service:
        await callback.answer("Услуга не найдена")
        return

    await state.update_data(service_id=service_id, service_name=service["name"], service_price=service["price"])
    await callback.message.edit_text(
        f"✅ Выбрана услуга: <b>{service['name']}</b> — {service['price']}₽\n\n"
        f"📅 <b>Выберите дату:</b>",
        reply_markup=dates_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(BookingState.choosing_date)


@router.callback_query(BookingState.choosing_date, F.data.startswith("book_date_"))
async def date_chosen(callback: CallbackQuery, state: FSMContext):
    date = callback.data.replace("book_date_", "")
    booked = await get_booked_times(date)
    slots = generate_time_slots(booked)

    if not slots:
        await callback.answer("На этот день нет свободного времени 😔", show_alert=True)
        return

    await state.update_data(date=date)
    date_fmt = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    await callback.message.edit_text(
        f"📅 Дата: <b>{date_fmt}</b>\n\n🕐 <b>Выберите время:</b>",
        reply_markup=times_keyboard(slots, date),
        parse_mode="HTML"
    )
    await state.set_state(BookingState.choosing_time)


@router.callback_query(F.data == "book_back_date")
async def back_to_date(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📅 <b>Выберите дату:</b>",
        reply_markup=dates_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(BookingState.choosing_date)


@router.callback_query(BookingState.choosing_time, F.data.startswith("book_time_"))
async def time_chosen(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    time = parts[-1]
    date = parts[-2]

    data = await state.get_data()
    date_fmt = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")

    await state.update_data(time=time, date=date)
    await callback.message.edit_text(
        f"📋 <b>Подтвердите запись:</b>\n\n"
        f"💅 Услуга: {data['service_name']}\n"
        f"📅 Дата: {date_fmt}\n"
        f"🕐 Время: {time}\n"
        f"💰 Стоимость: {data['service_price']}₽\n\n"
        f"Хотите добавить комментарий мастеру?",
        reply_markup=confirm_keyboard(),
        parse_mode="HTML"
    )
    await state.set_state(BookingState.confirming)


@router.callback_query(BookingState.confirming, F.data == "confirm_booking")
async def confirm_booking(callback: CallbackQuery, state: FSMContext, bot):
    data = await state.get_data()
    user = callback.from_user

    client = await get_or_create_client(
        telegram_id=user.id,
        name=user.full_name
    )

    appt_id = await create_appointment(
        client_id=client["id"],
        service_id=data["service_id"],
        date=data["date"],
        time=data["time"]
    )

    date_fmt = datetime.strptime(data["date"], "%Y-%m-%d").strftime("%d.%m.%Y")

    await callback.message.edit_text(
        f"✅ <b>Запись подтверждена!</b>\n\n"
        f"💅 {data['service_name']}\n"
        f"📅 {date_fmt} в {data['time']}\n"
        f"💰 {data['service_price']}₽\n\n"
        f"Ждём вас! За сутки и за 2 часа придёт напоминание 🔔",
        parse_mode="HTML"
    )

    # Уведомление мастеру
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🆕 <b>Новая запись!</b>\n\n"
            f"👤 Клиент: {user.full_name} (@{user.username or 'нет'})\n"
            f"💅 Услуга: {data['service_name']}\n"
            f"📅 Дата: {date_fmt}\n"
            f"🕐 Время: {data['time']}\n"
            f"💰 Стоимость: {data['service_price']}₽",
            parse_mode="HTML"
        )
    except Exception:
        pass

    await state.clear()
    await callback.message.answer("Главное меню:", reply_markup=main_menu_client())


@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Действие отменено.")
    await callback.message.answer("Главное меню:", reply_markup=main_menu_client())


@router.message(F.text == "🗓 Мои записи")
async def my_appointments(message: Message):
    client = await get_client_by_telegram_id(message.from_user.id)
    if not client:
        await message.answer("У вас пока нет записей. Нажмите '📅 Записаться'!")
        return

    appointments = await get_client_appointments(client["id"], upcoming=True)
    if not appointments:
        await message.answer("У вас нет предстоящих записей.\n\nЗапишитесь через '📅 Записаться'!")
        return

    text = "🗓 <b>Ваши предстоящие записи:</b>\n\n"
    for a in appointments:
        date_fmt = datetime.strptime(a["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
        text += f"📌 {date_fmt} в {a['time']} — {a['service_name']} ({a['price']}₽)\n"

    await message.answer(text, parse_mode="HTML",
                         reply_markup=cancel_appointments_keyboard(appointments))


@router.callback_query(F.data.startswith("cancel_appt_"))
async def cancel_appt(callback: CallbackQuery, bot):
    appt_id = int(callback.data.split("_")[-1])
    await cancel_appointment(appt_id)
    await callback.message.edit_text("✅ Запись отменена.")

    try:
        await bot.send_message(
            ADMIN_ID,
            f"❌ <b>Запись отменена клиентом</b>\n"
            f"ID записи: {appt_id}\n"
            f"Клиент: {callback.from_user.full_name}",
            parse_mode="HTML"
        )
    except Exception:
        pass
