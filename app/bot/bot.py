from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from loguru import logger
from app.config import settings


# Initialize bot
bot = None
dp = Dispatcher()


def get_bot() -> Bot:
    """Get or create bot instance."""
    global bot
    if bot is None and settings.telegram_bot_token:
        bot = Bot(
            token=settings.telegram_bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
    return bot


async def start_bot():
    """Start the bot."""
    global bot
    bot = get_bot()
    if bot:
        from app.bot.handlers import router
        dp.include_router(router)
        logger.info("Telegram bot started")
    else:
        logger.warning("Telegram bot token not configured, bot disabled")


async def stop_bot():
    """Stop the bot."""
    global bot
    if bot:
        await bot.session.close()
        logger.info("Telegram bot stopped")
