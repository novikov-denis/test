from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command, CommandStart
from loguru import logger
from app.database import async_session
from app.services import UserService


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Handle /start command."""
    async with async_session() as db:
        user_service = UserService(db)
        user, is_new = await user_service.get_or_create(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name,
        )
        await db.commit()
    
    if is_new:
        logger.info(f"New user registered: {message.from_user.id} (@{message.from_user.username})")
        await message.answer(
            "👋 <b>Добро пожаловать!</b>\n\n"
            "Вы успешно зарегистрированы в системе уведомлений Яндекс Трекера.\n\n"
            "Администратор добавит вас в нужные группы для получения уведомлений.\n\n"
            "Используйте /help для просмотра доступных команд."
        )
    else:
        await message.answer(
            "👋 <b>С возвращением!</b>\n\n"
            "Вы уже зарегистрированы в системе.\n\n"
            "Используйте /help для просмотра доступных команд."
        )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Handle /help command."""
    await message.answer(
        "📚 <b>Доступные команды:</b>\n\n"
        "/start - Регистрация в системе\n"
        "/help - Показать это сообщение\n"
        "/status - Проверить статус уведомлений\n"
        "/on - Включить уведомления\n"
        "/off - Выключить уведомления\n"
        "/mygroups - Показать мои группы\n"
        "/info - Информация о боте"
    )


@router.message(Command("status"))
async def cmd_status(message: Message):
    """Handle /status command."""
    async with async_session() as db:
        user_service = UserService(db)
        user = await user_service.get_by_telegram_id(message.from_user.id)
    
    if not user:
        await message.answer(
            "❌ Вы не зарегистрированы в системе.\n"
            "Используйте /start для регистрации."
        )
        return
    
    status_emoji = "✅" if user.notifications_enabled else "❌"
    active_emoji = "✅" if user.is_active else "❌"
    
    groups_text = ""
    if user.groups:
        groups_list = [f"• {g.name}" for g in user.groups]
        groups_text = "\n" + "\n".join(groups_list)
    else:
        groups_text = "\nВы не состоите ни в одной группе"
    
    await message.answer(
        f"📊 <b>Ваш статус:</b>\n\n"
        f"👤 Пользователь: {user.first_name or ''} {user.last_name or ''}\n"
        f"📧 Username: @{user.username or 'не указан'}\n"
        f"🎭 Роль: {user.role or 'не указана'}\n\n"
        f"{status_emoji} Уведомления: {'включены' if user.notifications_enabled else 'выключены'}\n"
        f"{active_emoji} Аккаунт: {'активен' if user.is_active else 'неактивен'}\n\n"
        f"👥 <b>Группы:</b>{groups_text}"
    )


@router.message(Command("on"))
async def cmd_notifications_on(message: Message):
    """Handle /on command - enable notifications."""
    async with async_session() as db:
        user_service = UserService(db)
        user = await user_service.get_by_telegram_id(message.from_user.id)
        
        if not user:
            await message.answer(
                "❌ Вы не зарегистрированы в системе.\n"
                "Используйте /start для регистрации."
            )
            return
        
        if user.notifications_enabled:
            await message.answer("✅ Уведомления уже включены.")
            return
        
        user.notifications_enabled = True
        await db.commit()
    
    logger.info(f"User {message.from_user.id} enabled notifications")
    await message.answer("✅ Уведомления включены!")


@router.message(Command("off"))
async def cmd_notifications_off(message: Message):
    """Handle /off command - disable notifications."""
    async with async_session() as db:
        user_service = UserService(db)
        user = await user_service.get_by_telegram_id(message.from_user.id)
        
        if not user:
            await message.answer(
                "❌ Вы не зарегистрированы в системе.\n"
                "Используйте /start для регистрации."
            )
            return
        
        if not user.notifications_enabled:
            await message.answer("❌ Уведомления уже выключены.")
            return
        
        user.notifications_enabled = False
        await db.commit()
    
    logger.info(f"User {message.from_user.id} disabled notifications")
    await message.answer("❌ Уведомления выключены.")


@router.message(Command("mygroups"))
async def cmd_my_groups(message: Message):
    """Handle /mygroups command."""
    async with async_session() as db:
        user_service = UserService(db)
        user = await user_service.get_by_telegram_id(message.from_user.id)
    
    if not user:
        await message.answer(
            "❌ Вы не зарегистрированы в системе.\n"
            "Используйте /start для регистрации."
        )
        return
    
    if not user.groups:
        await message.answer(
            "👥 <b>Мои группы:</b>\n\n"
            "Вы не состоите ни в одной группе.\n"
            "Обратитесь к администратору для добавления в группы."
        )
        return
    
    groups_text = ""
    for group in user.groups:
        status = "✅" if group.is_active else "❌"
        groups_text += f"\n{status} <b>{group.name}</b>"
        if group.description:
            groups_text += f"\n   {group.description}"
        groups_text += "\n"
    
    await message.answer(f"👥 <b>Мои группы:</b>\n{groups_text}")


@router.message(Command("info"))
async def cmd_info(message: Message):
    """Handle /info command."""
    await message.answer(
        "ℹ️ <b>О боте:</b>\n\n"
        "Этот бот отправляет уведомления о событиях из Яндекс Трекера.\n\n"
        "🔹 Создание задач\n"
        "🔹 Изменение статуса\n"
        "🔹 Комментарии\n"
        "🔹 И другие события\n\n"
        "Администратор настраивает, какие уведомления и кому отправляются.\n\n"
        "Для управления используйте веб-интерфейс администратора."
    )
