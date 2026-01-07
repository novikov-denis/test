import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy import select
from app.database import get_session
from app.models import User

# Configure logging
logging.basicConfig(level=logging.INFO)

API_TOKEN = os.getenv("BOT_TOKEN", "123:ABC_PLACEHOLDER_TOKEN")

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

async def register_user(message: Message):
    async for session in get_session():
        stmt = select(User).where(User.telegram_id == message.from_user.id)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(
                telegram_id=message.from_user.id,
                full_name=message.from_user.full_name,
                username=message.from_user.username
            )
            session.add(user)
            await session.commit()
            await message.answer(f"Hello, {message.from_user.full_name}! You have been registered.")
        else:
            await message.answer("You are already registered.")

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await register_user(message)

@dp.message(Command("id"))
async def cmd_id(message: Message):
    await message.answer(f"Your Telegram ID: {message.from_user.id}")

async def start_bot():
    if API_TOKEN == "123:ABC_PLACEHOLDER_TOKEN":
        logging.warning("BOT_TOKEN is not set. Bot will not function correctly.")
        return
    await dp.start_polling(bot)

async def send_message_to_user(user_id: int, text: str):
    try:
        await bot.send_message(user_id, text)
    except Exception as e:
        logging.error(f"Failed to send message to {user_id}: {e}")
