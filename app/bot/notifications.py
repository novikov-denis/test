from typing import List, Optional
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from loguru import logger
from app.bot.bot import get_bot
from app.models import User, NotificationRule
from app.schemas.webhook import YandexTrackerWebhook


async def send_notification(telegram_id: int, message: str) -> bool:
    """Send notification to a user."""
    bot = get_bot()
    if not bot:
        logger.warning("Bot not initialized, cannot send notification")
        return False
    
    try:
        await bot.send_message(chat_id=telegram_id, text=message)
        logger.info(f"Notification sent to {telegram_id}")
        return True
    except TelegramForbiddenError:
        logger.warning(f"User {telegram_id} blocked the bot")
        return False
    except TelegramBadRequest as e:
        logger.error(f"Failed to send notification to {telegram_id}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error sending notification to {telegram_id}: {e}")
        return False


async def send_tracker_notification(
    users: List[User],
    webhook: YandexTrackerWebhook,
    rule: NotificationRule,
) -> int:
    """Send tracker notification to multiple users."""
    if not users:
        return 0
    
    # Format message
    message = format_notification_message(webhook, rule)
    
    # Send to all users
    sent_count = 0
    for user in users:
        if await send_notification(user.telegram_id, message):
            sent_count += 1
    
    return sent_count


def format_notification_message(
    webhook: YandexTrackerWebhook,
    rule: Optional[NotificationRule] = None,
) -> str:
    """Format notification message from webhook data."""
    # Use custom template if provided
    if rule and rule.message_template:
        return format_custom_template(webhook, rule.message_template)
    
    # Default formatting
    return format_default_message(webhook)


def format_default_message(webhook: YandexTrackerWebhook) -> str:
    """Format default notification message."""
    event_type = webhook.event or "unknown"
    event_emoji = get_event_emoji(event_type)
    event_text = get_event_text(event_type)
    
    lines = [f"{event_emoji} <b>{event_text}</b>"]
    
    if webhook.issue:
        issue = webhook.issue
        
        # Issue key and summary
        if issue.key:
            issue_url = f"https://tracker.yandex.ru/{issue.key}"
            lines.append(f"\n🎫 <a href='{issue_url}'>{issue.key}</a>")
        
        if issue.summary:
            lines.append(f"📝 {issue.summary}")
        
        # Queue
        if issue.queue and issue.queue.display:
            lines.append(f"📂 Очередь: {issue.queue.display}")
        
        # Type
        if issue.type and issue.type.display:
            lines.append(f"📋 Тип: {issue.type.display}")
        
        # Priority
        if issue.priority and issue.priority.display:
            priority_emoji = get_priority_emoji(issue.priority.key)
            lines.append(f"{priority_emoji} Приоритет: {issue.priority.display}")
        
        # Status
        if issue.status and issue.status.display:
            lines.append(f"📊 Статус: {issue.status.display}")
        
        # Author
        if issue.createdBy:
            author = issue.createdBy.display or issue.createdBy.login
            if author:
                lines.append(f"👤 Автор: {author}")
        
        # Assignee
        if issue.assignee:
            assignee = issue.assignee.display or issue.assignee.login
            if assignee:
                lines.append(f"👷 Исполнитель: {assignee}")
    
    # Updated by (for update events)
    if webhook.updatedBy:
        updater = webhook.updatedBy.display or webhook.updatedBy.login
        if updater:
            lines.append(f"\n✏️ Изменил: {updater}")
    
    # Updated fields
    if webhook.updatedFields:
        fields_text = format_updated_fields(webhook.updatedFields)
        if fields_text:
            lines.append(f"\n📝 Изменения:\n{fields_text}")
    
    return "\n".join(lines)


def format_custom_template(webhook: YandexTrackerWebhook, template: str) -> str:
    """Format notification using custom template."""
    # Replace placeholders with actual values
    replacements = {
        "{event}": webhook.event or "",
        "{event_text}": get_event_text(webhook.event or ""),
    }
    
    if webhook.issue:
        issue = webhook.issue
        replacements.update({
            "{issue_key}": issue.key or "",
            "{issue_summary}": issue.summary or "",
            "{issue_description}": issue.description or "",
            "{queue}": issue.queue.display if issue.queue else "",
            "{queue_key}": issue.queue.key if issue.queue else "",
            "{type}": issue.type.display if issue.type else "",
            "{priority}": issue.priority.display if issue.priority else "",
            "{status}": issue.status.display if issue.status else "",
            "{author}": (issue.createdBy.display or issue.createdBy.login) if issue.createdBy else "",
            "{assignee}": (issue.assignee.display or issue.assignee.login) if issue.assignee else "",
        })
    
    if webhook.updatedBy:
        replacements["{updated_by}"] = webhook.updatedBy.display or webhook.updatedBy.login or ""
    
    result = template
    for key, value in replacements.items():
        result = result.replace(key, value)
    
    return result


def get_event_emoji(event_type: str) -> str:
    """Get emoji for event type."""
    emoji_map = {
        "issue.created": "🆕",
        "issue.updated": "✏️",
        "issue.deleted": "🗑️",
        "comment.created": "💬",
        "comment.updated": "📝",
        "comment.deleted": "❌",
    }
    return emoji_map.get(event_type, "📣")


def get_event_text(event_type: str) -> str:
    """Get human-readable text for event type."""
    text_map = {
        "issue.created": "Создана новая задача",
        "issue.updated": "Задача обновлена",
        "issue.deleted": "Задача удалена",
        "comment.created": "Добавлен комментарий",
        "comment.updated": "Комментарий изменён",
        "comment.deleted": "Комментарий удалён",
    }
    return text_map.get(event_type, f"Событие: {event_type}")


def get_priority_emoji(priority_key: Optional[str]) -> str:
    """Get emoji for priority."""
    if not priority_key:
        return "⚪"
    
    priority_key = priority_key.lower()
    emoji_map = {
        "critical": "🔴",
        "blocker": "🔴",
        "high": "🟠",
        "normal": "🟡",
        "medium": "🟡",
        "low": "🟢",
        "minor": "⚪",
    }
    return emoji_map.get(priority_key, "⚪")


def format_updated_fields(updated_fields: list) -> str:
    """Format updated fields for notification."""
    if not updated_fields:
        return ""
    
    lines = []
    for field in updated_fields[:5]:  # Limit to 5 fields
        field_name = field.get("field", {}).get("display", "")
        if not field_name:
            continue
        
        from_value = field.get("from", {})
        to_value = field.get("to", {})
        
        from_display = from_value.get("display") if isinstance(from_value, dict) else str(from_value) if from_value else ""
        to_display = to_value.get("display") if isinstance(to_value, dict) else str(to_value) if to_value else ""
        
        if from_display and to_display:
            lines.append(f"• {field_name}: {from_display} → {to_display}")
        elif to_display:
            lines.append(f"• {field_name}: → {to_display}")
        elif from_display:
            lines.append(f"• {field_name}: {from_display} → (удалено)")
    
    return "\n".join(lines)
