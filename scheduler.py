import asyncio
import logging
from aiogram import Bot
from database import get_upcoming_appointments_for_reminder, mark_reminded

logger = logging.getLogger(__name__)


async def send_reminders(bot: Bot):
    """Отправляет напоминания клиентам за 24 часа и за 2 часа"""
    for hours in [24, 2]:
        appointments = await get_upcoming_appointments_for_reminder(hours)
        for appt in appointments:
            try:
                tg_id = appt.get("telegram_id")
                if not tg_id:
                    continue

                if hours == 24:
                    text = (
                        f"⏰ <b>Напоминание о визите завтра!</b>\n\n"
                        f"📅 Дата: {appt['date']}\n"
                        f"🕐 Время: {appt['time']}\n"
                        f"💅 Услуга: {appt['service_name']}\n\n"
                        f"Ждём вас! Если нужно перенести — напишите нам."
                    )
                else:
                    text = (
                        f"🔔 <b>Напоминание — через 2 часа!</b>\n\n"
                        f"📅 Дата: {appt['date']}\n"
                        f"🕐 Время: {appt['time']}\n"
                        f"💅 Услуга: {appt['service_name']}\n\n"
                        f"Ждём вас совсем скоро! 💅"
                    )

                await bot.send_message(tg_id, text, parse_mode="HTML")
                await mark_reminded(appt["id"], hours)
                logger.info(f"Напоминание отправлено клиенту {tg_id} за {hours}ч")
            except Exception as e:
                logger.error(f"Ошибка отправки напоминания: {e}")


async def reminder_loop(bot: Bot):
    while True:
        try:
            await send_reminders(bot)
        except Exception as e:
            logger.error(f"Ошибка в планировщике: {e}")
        await asyncio.sleep(60 * 15)  # Проверка каждые 15 минут


async def start_scheduler(bot: Bot):
    asyncio.create_task(reminder_loop(bot))
    logger.info("Планировщик напоминаний запущен ✅")
