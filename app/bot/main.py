import asyncio
import logging

from aiogram import Bot, Dispatcher

from app.bot.config import BOT_TOKEN
from app.bot.handlers import auth, menu, orders
from app.bot.middlewares import DbSessionMiddleware
from app.db.session import init_db

logging.basicConfig(level=logging.INFO)


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.message.middleware(DbSessionMiddleware())
    dispatcher.callback_query.middleware(DbSessionMiddleware())
    dispatcher.include_router(auth.router)
    dispatcher.include_router(menu.router)
    dispatcher.include_router(orders.router)
    return dispatcher


async def main() -> None:
    await init_db()
    bot = Bot(BOT_TOKEN)
    dispatcher = build_dispatcher()
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
