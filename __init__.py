from aiogram import Dispatcher
from .admin import router as admin_router
from .booking import router as booking_router
from .client import router as client_router


def register_all_handlers(dp: Dispatcher):
    dp.include_router(admin_router)
    dp.include_router(booking_router)
    dp.include_router(client_router)
