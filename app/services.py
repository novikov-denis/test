import json
import logging
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_session
from app.models import RequestLog, NotificationRule, User, Group, UserGroupLink
from app.bot import send_message_to_user

logger = logging.getLogger(__name__)

async def process_tracker_webhook(payload: dict):
    # 1. Log the request
    payload_str = json.dumps(payload)
    async for session in get_session():
        log_entry = RequestLog(payload=payload_str, status="processing")
        session.add(log_entry)
        await session.commit()
        await session.refresh(log_entry)
        
        try:
            # 2. Extract info
            # Assumption: Yandex Tracker payload structure
            # Adjust based on actual payload. 
            # Often: event='issue_created', issue={key='...', summary='...', queue={key='...'}, ...}
            
            event = payload.get('event')
            issue = payload.get('issue', {})
            issue_key = issue.get('key', 'UNKNOWN')
            summary = issue.get('summary', 'No summary')
            queue = issue.get('queue', {}).get('key', 'UNKNOWN')
            
            # 3. Match Rules
            # We fetch all rules and check them against the payload
            # In a real app, we might optimize this query
            
            stmt = select(NotificationRule).options(selectinload(NotificationRule.group).options(selectinload(Group.users)))
            result = await session.execute(stmt)
            rules = result.scalars().all()
            
            matched_groups = set()
            
            for rule in rules:
                # Check condition
                # field can be nested like "issue.queue.key"
                # For simplicity, we implement simple checks:
                # "queue" -> matches queue key
                # "summary" -> summary contains value
                
                match = False
                if rule.condition_field == "queue" and rule.condition_value == queue:
                    match = True
                elif rule.condition_field == "summary" and rule.condition_value.lower() in summary.lower():
                    match = True
                elif rule.condition_field == "event" and rule.condition_value == event:
                    match = True
                
                if match:
                    matched_groups.add(rule.group)
            
            # 4. Send Notifications
            message_text = (
                f"🔔 <b>New Tracker Event</b>\n"
                f"<b>Event:</b> {event}\n"
                f"<b>Key:</b> {issue_key}\n"
                f"<b>Queue:</b> {queue}\n"
                f"<b>Summary:</b> {summary}"
            )
            
            notified_users = set()
            for group in matched_groups:
                for user in group.users:
                    if user.id not in notified_users:
                        await send_message_to_user(user.telegram_id, message_text)
                        notified_users.add(user.id)
            
            log_entry.status = "processed"
            
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            log_entry.status = f"error: {str(e)}"
        
        await session.commit()
