from typing import Dict, Any
from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger
from app.database import get_db, async_session
from app.services import TrackerService, NotificationService
from app.schemas.webhook import YandexTrackerWebhook
from app.bot.notifications import send_tracker_notification


router = APIRouter(prefix="/webhook", tags=["Webhook"])


async def process_webhook_notification(request_id: int, webhook_data: Dict[str, Any]):
    """Background task to process webhook and send notifications."""
    async with async_session() as db:
        try:
            tracker_service = TrackerService(db)
            notification_service = NotificationService(db)
            
            # Parse webhook
            webhook = YandexTrackerWebhook(**webhook_data)
            
            # Find matching rules
            matching_rules = await notification_service.find_matching_rules(webhook)
            
            if not matching_rules:
                logger.info(f"No matching rules for request {request_id}")
                await tracker_service.mark_processed(request_id, notifications_sent=0)
                await db.commit()
                return
            
            # Send notifications
            total_sent = 0
            for rule in matching_rules:
                users = await notification_service.get_users_for_rule(rule)
                if users:
                    sent = await send_tracker_notification(users, webhook, rule)
                    total_sent += sent
                    logger.info(f"Sent {sent} notifications for rule '{rule.name}'")
            
            # Mark as processed
            await tracker_service.mark_processed(request_id, notifications_sent=total_sent)
            await db.commit()
            
            logger.info(f"Request {request_id} processed, {total_sent} notifications sent")
            
        except Exception as e:
            logger.error(f"Error processing webhook {request_id}: {e}")
            try:
                await tracker_service.mark_processed(request_id, error=str(e))
                await db.commit()
            except Exception:
                pass


@router.post("/yandex-tracker")
async def yandex_tracker_webhook(
    payload: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Handle Yandex Tracker webhook.
    
    This endpoint receives webhooks from Yandex Tracker and:
    1. Stores the request in the database
    2. Schedules background processing to send notifications
    
    Webhook payload example:
    ```json
    {
        "event": "issue.created",
        "issue": {
            "key": "TASK-123",
            "summary": "New task",
            "queue": {"key": "TASK", "display": "Tasks"},
            "status": {"key": "open", "display": "Open"},
            "priority": {"key": "normal", "display": "Normal"},
            "type": {"key": "task", "display": "Task"}
        }
    }
    ```
    """
    try:
        # Parse webhook
        webhook = YandexTrackerWebhook(**payload)
        
        # Store request
        tracker_service = TrackerService(db)
        request = await tracker_service.create_from_webhook(webhook, payload)
        
        logger.info(
            f"Received webhook: event={webhook.event}, "
            f"issue={webhook.issue.key if webhook.issue else 'N/A'}"
        )
        
        # Schedule background processing
        background_tasks.add_task(
            process_webhook_notification,
            request.id,
            payload,
        )
        
        return {
            "status": "accepted",
            "request_id": request.id,
            "event": webhook.event,
            "issue_key": webhook.issue.key if webhook.issue else None,
        }
        
    except Exception as e:
        logger.error(f"Error handling webhook: {e}")
        
        # Still try to store the raw request
        try:
            tracker_service = TrackerService(db)
            from app.models import TrackerRequest
            request = TrackerRequest(
                raw_payload=payload,
                processing_error=str(e),
            )
            db.add(request)
            await db.flush()
        except Exception:
            pass
        
        return {
            "status": "error",
            "error": str(e),
        }


@router.post("/test")
async def test_webhook(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Test webhook endpoint for debugging.
    
    Creates a test webhook event that can be used to verify
    the notification system is working correctly.
    """
    test_payload = {
        "event": "issue.created",
        "issue": {
            "key": "TEST-1",
            "summary": "Тестовая задача для проверки уведомлений",
            "description": "Это тестовая задача, созданная через API для проверки системы уведомлений.",
            "queue": {"key": "TEST", "display": "Тестовая очередь"},
            "status": {"key": "open", "display": "Открыт"},
            "priority": {"key": "normal", "display": "Средний"},
            "type": {"key": "task", "display": "Задача"},
            "createdBy": {"login": "test_user", "display": "Тестовый пользователь"},
        },
    }
    
    # Parse and store
    webhook = YandexTrackerWebhook(**test_payload)
    tracker_service = TrackerService(db)
    request = await tracker_service.create_from_webhook(webhook, test_payload)
    
    logger.info("Created test webhook request")
    
    # Schedule processing
    background_tasks.add_task(
        process_webhook_notification,
        request.id,
        test_payload,
    )
    
    return {
        "status": "test_created",
        "request_id": request.id,
        "message": "Test webhook created and scheduled for processing",
    }
