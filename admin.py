from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command
from datetime import datetime

from config import ADMIN_ID
from database import (
    get_appointments_for_date, get_all_upcoming_appointments,
    get_all_clients, get_services, add_service, delete_service,
    get_finance_stats, get_finance_history, add_income, add_expense,
    get_reviews, get_average_rating, cancel_appointment
)
from keyboards import (
    main_menu_admin, admin_services_keyboard,
    finance_period_keyboard, main_menu_client
)

router = Router()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


class AdminState(StatesGroup):
    adding_service_name = State()
    adding_service_price = State()
    adding_service_duration = State()
    adding_income_amount = State()
    adding_income_desc = State()
    adding_expense_amount = State()
    adding_expense_desc = State()
    adding_appointment_client = State()
    adding_appointment_service = State()
    adding_appointment_date = State()
    adding_appointment_time = State()


# ── СТАРТ / МЕНЮ ─────────────────────────────────────────

@router.message(Command("start"))
async def cmd_start(message: Message):
    if is_admin(message.from_user.id):
        await message.answer(
            f"👑 Добро пожаловать, мастер!\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"⚙️ <b>Панель управления</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📅 Смотри записи на сегодня и будущие\n"
            f"👥 Управляй базой клиентов\n"
            f"💰 Веди учёт доходов и расходов\n"
            f"⚙️ Настраивай услуги и цены\n"
            f"⭐ Читай отзывы клиентов\n"
            f"📊 Смотри статистику\n\n"
            f"Выбери раздел в меню ниже 👇",
            reply_markup=main_menu_admin(),
            parse_mode="HTML"
        )
    else:
        from keyboards import main_menu_client
        await message.answer(
            f"💅 <b>Привет, {message.from_user.first_name}!</b>\n\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"✨ Добро пожаловать!\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            f"Я помогу тебе:\n\n"
            f"📅 <b>Записаться</b> — выбери удобную дату и время\n"
            f"🗓 <b>Мои записи</b> — посмотри или отмени визит\n"
            f"💅 <b>Услуги и цены</b> — полный прайс-лист\n"
            f"⭐ <b>Отзыв</b> — оцени работу мастера\n"
            f"👤 <b>Профиль</b> — твои данные\n\n"
            f"🔔 Напоминания придут автоматически\n"
            f"   — за <b>24 часа</b> и за <b>2 часа</b> до визита\n\n"
            f"Выбери что тебя интересует 👇",
            reply_markup=main_menu_client(),
            parse_mode="HTML"
        )


# ── ЗАПИСИ ───────────────────────────────────────────────

@router.message(F.text == "📅 Записи на сегодня", F.from_user.id == ADMIN_ID)
async def today_appointments(message: Message):
    today = datetime.now().strftime("%Y-%m-%d")
    appointments = await get_appointments_for_date(today)

    if not appointments:
        await message.answer("📭 На сегодня записей нет.")
        return

    text = f"📅 <b>Записи на сегодня ({datetime.now().strftime('%d.%m.%Y')}):</b>\n\n"
    total = 0
    for a in appointments:
        text += (
            f"🕐 <b>{a['time']}</b> — {a['client_name']}\n"
            f"   💅 {a['service_name']} — {a['price']}₽\n"
            f"   📞 {a.get('phone', 'нет телефона')}\n\n"
        )
        total += a["price"]
    text += f"💰 <b>Итого за день: {total}₽</b>"

    await message.answer(text, parse_mode="HTML")


@router.message(F.text == "📆 Все записи", F.from_user.id == ADMIN_ID)
async def all_appointments(message: Message):
    appointments = await get_all_upcoming_appointments()

    if not appointments:
        await message.answer("📭 Предстоящих записей нет.")
        return

    text = "📆 <b>Предстоящие записи:</b>\n\n"
    prev_date = None
    for a in appointments:
        date_fmt = datetime.strptime(a["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
        if date_fmt != prev_date:
            text += f"\n📅 <b>{date_fmt}</b>\n"
            prev_date = date_fmt
        text += f"  {a['time']} — {a['client_name']} ({a['service_name']}, {a['price']}₽)\n"

    await message.answer(text, parse_mode="HTML")


# ── КЛИЕНТЫ ──────────────────────────────────────────────

@router.message(F.text == "👥 Клиенты", F.from_user.id == ADMIN_ID)
async def all_clients(message: Message):
    clients = await get_all_clients()
    if not clients:
        await message.answer("Клиентов пока нет.")
        return

    text = f"👥 <b>Все клиенты ({len(clients)}):</b>\n\n"
    for c in clients:
        text += f"👤 {c['name']}"
        if c.get("phone"):
            text += f" — {c['phone']}"
        text += "\n"

    await message.answer(text, parse_mode="HTML")


# ── УСЛУГИ ───────────────────────────────────────────────

@router.message(F.text == "⚙️ Услуги", F.from_user.id == ADMIN_ID)
async def manage_services(message: Message):
    services = await get_services()
    await message.answer(
        "⚙️ <b>Управление услугами:</b>",
        reply_markup=admin_services_keyboard(services),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "add_service", F.from_user.id == ADMIN_ID)
async def start_add_service(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Введите название новой услуги:")
    await state.set_state(AdminState.adding_service_name)


@router.message(AdminState.adding_service_name, F.from_user.id == ADMIN_ID)
async def add_service_name(message: Message, state: FSMContext):
    await state.update_data(service_name=message.text)
    await message.answer("Введите цену (только цифры, в рублях):")
    await state.set_state(AdminState.adding_service_price)


@router.message(AdminState.adding_service_price, F.from_user.id == ADMIN_ID)
async def add_service_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введите только цифры:")
        return
    await state.update_data(service_price=int(message.text))
    await message.answer("Введите длительность в минутах:")
    await state.set_state(AdminState.adding_service_duration)


@router.message(AdminState.adding_service_duration, F.from_user.id == ADMIN_ID)
async def add_service_duration(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введите только цифры:")
        return
    data = await state.get_data()
    await add_service(data["service_name"], data["service_price"], int(message.text))
    await message.answer(
        f"✅ Услуга <b>{data['service_name']}</b> добавлена!",
        parse_mode="HTML",
        reply_markup=main_menu_admin()
    )
    await state.clear()


@router.callback_query(F.data.startswith("edit_service_"), F.from_user.id == ADMIN_ID)
async def edit_service(callback: CallbackQuery):
    service_id = int(callback.data.split("_")[-1])
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🗑 Удалить услугу", callback_data=f"delete_service_{service_id}")
    ]])
    await callback.message.answer("Что сделать с услугой?", reply_markup=kb)


@router.callback_query(F.data.startswith("delete_service_"), F.from_user.id == ADMIN_ID)
async def confirm_delete_service(callback: CallbackQuery):
    service_id = int(callback.data.split("_")[-1])
    await delete_service(service_id)
    await callback.message.edit_text("✅ Услуга удалена.")


# ── ФИНАНСЫ ──────────────────────────────────────────────

@router.message(F.text == "💰 Финансы", F.from_user.id == ADMIN_ID)
async def finances(message: Message):
    stats = await get_finance_stats("month")
    profit = stats["income"] - stats["expense"]
    text = (
        f"💰 <b>Финансы за текущий месяц:</b>\n\n"
        f"📈 Доходы: {stats['income']}₽\n"
        f"📉 Расходы: {stats['expense']}₽\n"
        f"💵 Прибыль: {profit}₽\n"
    )
    await message.answer(text, reply_markup=finance_period_keyboard(), parse_mode="HTML")


@router.callback_query(F.data.startswith("finance_"), F.from_user.id == ADMIN_ID)
async def finance_callback(callback: CallbackQuery, state: FSMContext):
    action = callback.data.replace("finance_", "")

    if action in ["week", "month", "year"]:
        stats = await get_finance_stats(action)
        profit = stats["income"] - stats["expense"]
        periods = {"week": "неделю", "month": "месяц", "year": "год"}
        text = (
            f"💰 <b>Финансы за {periods[action]}:</b>\n\n"
            f"📈 Доходы: {stats['income']}₽\n"
            f"📉 Расходы: {stats['expense']}₽\n"
            f"💵 Прибыль: {profit}₽\n"
        )
        await callback.message.edit_text(text, reply_markup=finance_period_keyboard(), parse_mode="HTML")

    elif action == "add_income":
        await callback.message.answer("Введите сумму дохода:")
        await state.set_state(AdminState.adding_income_amount)

    elif action == "add_expense":
        await callback.message.answer("Введите сумму расхода:")
        await state.set_state(AdminState.adding_expense_amount)


@router.message(AdminState.adding_income_amount, F.from_user.id == ADMIN_ID)
async def income_amount(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите только цифры:")
        return
    await state.update_data(amount=int(message.text))
    await message.answer("Введите описание (например: маникюр Анна):")
    await state.set_state(AdminState.adding_income_desc)


@router.message(AdminState.adding_income_desc, F.from_user.id == ADMIN_ID)
async def income_desc(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_income(data["amount"], message.text)
    await message.answer(f"✅ Доход {data['amount']}₽ записан!", reply_markup=main_menu_admin())
    await state.clear()


@router.message(AdminState.adding_expense_amount, F.from_user.id == ADMIN_ID)
async def expense_amount(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите только цифры:")
        return
    await state.update_data(amount=int(message.text))
    await message.answer("Введите описание расхода (например: гель-лак OPI):")
    await state.set_state(AdminState.adding_expense_desc)


@router.message(AdminState.adding_expense_desc, F.from_user.id == ADMIN_ID)
async def expense_desc(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_expense(data["amount"], message.text)
    await message.answer(f"✅ Расход {data['amount']}₽ записан!", reply_markup=main_menu_admin())
    await state.clear()


# ── СТАТИСТИКА ───────────────────────────────────────────

@router.message(F.text == "📊 Статистика", F.from_user.id == ADMIN_ID)
async def statistics(message: Message):
    clients = await get_all_clients()
    stats_month = await get_finance_stats("month")
    avg_rating, reviews_count = await get_average_rating()
    upcoming = await get_all_upcoming_appointments()

    text = (
        f"📊 <b>Статистика:</b>\n\n"
        f"👥 Всего клиентов: {len(clients)}\n"
        f"📅 Предстоящих записей: {len(upcoming)}\n\n"
        f"💰 Доход за месяц: {stats_month['income']}₽\n"
        f"💸 Расходы за месяц: {stats_month['expense']}₽\n"
        f"💵 Прибыль за месяц: {stats_month['income'] - stats_month['expense']}₽\n\n"
        f"⭐ Средняя оценка: {avg_rating} ({reviews_count} отзывов)\n"
    )
    await message.answer(text, parse_mode="HTML")


# ── ОТЗЫВЫ ───────────────────────────────────────────────

@router.message(F.text == "⭐ Отзывы", F.from_user.id == ADMIN_ID)
async def admin_reviews(message: Message):
    reviews = await get_reviews(10)
    avg, count = await get_average_rating()

    if not reviews:
        await message.answer("Отзывов пока нет.")
        return

    text = f"⭐ <b>Отзывы клиентов</b> (средняя оценка: {avg}/5, всего: {count})\n\n"
    for r in reviews:
        stars = "⭐" * r["rating"]
        text += f"{stars} <b>{r['client_name']}</b>\n"
        if r.get("text"):
            text += f"   {r['text']}\n"
        text += "\n"

    await message.answer(text, parse_mode="HTML")
