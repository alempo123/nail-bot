from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from datetime import datetime, timedelta


def main_menu_client():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, keyboard=[
        [KeyboardButton(text="📅 Записаться"), KeyboardButton(text="🗓 Мои записи")],
        [KeyboardButton(text="💅 Услуги и цены"), KeyboardButton(text="⭐ Оставить отзыв")],
        [KeyboardButton(text="👤 Мой профиль")],
    ])
    return kb


def main_menu_admin():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, keyboard=[
        [KeyboardButton(text="📅 Записи на сегодня"), KeyboardButton(text="📆 Все записи")],
        [KeyboardButton(text="➕ Добавить запись"), KeyboardButton(text="👥 Клиенты")],
        [KeyboardButton(text="💰 Финансы"), KeyboardButton(text="⭐ Отзывы")],
        [KeyboardButton(text="⚙️ Услуги"), KeyboardButton(text="📊 Статистика")],
    ])
    return kb


def services_keyboard(services: list, prefix="book"):
    buttons = []
    for s in services:
        buttons.append([InlineKeyboardButton(
            text=f"{s['name']} — {s['price']}₽ ({s['duration']} мин)",
            callback_data=f"{prefix}_service_{s['id']}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def dates_keyboard(days_ahead=14):
    buttons = []
    today = datetime.now()
    row = []
    for i in range(days_ahead):
        day = today + timedelta(days=i)
        label = day.strftime("%d.%m %a")
        label = label.replace("Mon", "Пн").replace("Tue", "Вт").replace("Wed", "Ср")
        label = label.replace("Thu", "Чт").replace("Fri", "Пт").replace("Sat", "Сб").replace("Sun", "Вс")
        row.append(InlineKeyboardButton(
            text=label,
            callback_data=f"book_date_{day.strftime('%Y-%m-%d')}"
        ))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def times_keyboard(available_times: list, date: str):
    buttons = []
    row = []
    for t in available_times:
        row.append(InlineKeyboardButton(
            text=t,
            callback_data=f"book_time_{date}_{t}"
        ))
        if len(row) == 4:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="book_back_date")])
    buttons.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_keyboard(appointment_id=None):
    if appointment_id:
        buttons = [
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{appointment_id}")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_appt_{appointment_id}")],
        ]
    else:
        buttons = [
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_booking")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel")],
        ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cancel_appointments_keyboard(appointments: list):
    buttons = []
    for a in appointments:
        buttons.append([InlineKeyboardButton(
            text=f"❌ {a['date']} {a['time']} — {a['service_name']}",
            callback_data=f"cancel_appt_{a['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def rating_keyboard(appointment_id: int):
    stars = ["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"]
    buttons = []
    row = []
    for i, s in enumerate(stars, 1):
        row.append(InlineKeyboardButton(
            text=s, callback_data=f"review_rating_{appointment_id}_{i}"
        ))
    buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_services_keyboard(services: list):
    buttons = []
    for s in services:
        buttons.append([InlineKeyboardButton(
            text=f"✏️ {s['name']} — {s['price']}₽",
            callback_data=f"edit_service_{s['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="➕ Добавить услугу", callback_data="add_service")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def finance_period_keyboard():
    buttons = [
        [
            InlineKeyboardButton(text="Неделя", callback_data="finance_week"),
            InlineKeyboardButton(text="Месяц", callback_data="finance_month"),
            InlineKeyboardButton(text="Год", callback_data="finance_year"),
        ],
        [
            InlineKeyboardButton(text="➕ Доход", callback_data="finance_add_income"),
            InlineKeyboardButton(text="➖ Расход", callback_data="finance_add_expense"),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
