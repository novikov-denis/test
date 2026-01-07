from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models import NotificationRule, Group, User
from app.schemas.notification_rule import NotificationRuleCreate, NotificationRuleUpdate
from app.schemas.webhook import YandexTrackerWebhook


class NotificationService:
    """Service for managing notification rules."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, rule_id: int) -> Optional[NotificationRule]:
        """Get notification rule by ID."""
        result = await self.db.execute(
            select(NotificationRule)
            .options(selectinload(NotificationRule.group))
            .where(NotificationRule.id == rule_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        page: int = 1,
        per_page: int = 20,
        is_active: Optional[bool] = None,
        group_id: Optional[int] = None,
        event_type: Optional[str] = None,
    ) -> tuple[List[NotificationRule], int]:
        """Get all notification rules with pagination."""
        query = select(NotificationRule).options(selectinload(NotificationRule.group))
        count_query = select(func.count(NotificationRule.id))
        
        if is_active is not None:
            query = query.where(NotificationRule.is_active == is_active)
            count_query = count_query.where(NotificationRule.is_active == is_active)
        
        if group_id is not None:
            query = query.where(NotificationRule.group_id == group_id)
            count_query = count_query.where(NotificationRule.group_id == group_id)
        
        if event_type:
            query = query.where(NotificationRule.event_type == event_type)
            count_query = count_query.where(NotificationRule.event_type == event_type)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated results
        query = query.order_by(NotificationRule.created_at.desc())
        query = query.offset((page - 1) * per_page).limit(per_page)
        
        result = await self.db.execute(query)
        rules = result.scalars().all()
        
        return list(rules), total
    
    async def create(self, rule_data: NotificationRuleCreate) -> NotificationRule:
        """Create a new notification rule."""
        rule = NotificationRule(
            name=rule_data.name,
            description=rule_data.description,
            conditions=rule_data.conditions,
            event_type=rule_data.event_type,
            queue_key=rule_data.queue_key,
            priority=rule_data.priority,
            issue_type=rule_data.issue_type,
            group_id=rule_data.group_id,
            message_template=rule_data.message_template,
        )
        self.db.add(rule)
        await self.db.flush()
        await self.db.refresh(rule)
        return rule
    
    async def update(self, rule_id: int, rule_data: NotificationRuleUpdate) -> Optional[NotificationRule]:
        """Update an existing notification rule."""
        rule = await self.get_by_id(rule_id)
        if not rule:
            return None
        
        update_data = rule_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(rule, field, value)
        
        await self.db.flush()
        await self.db.refresh(rule)
        return rule
    
    async def delete(self, rule_id: int) -> bool:
        """Delete a notification rule."""
        rule = await self.get_by_id(rule_id)
        if not rule:
            return False
        
        await self.db.delete(rule)
        return True
    
    async def find_matching_rules(self, webhook: YandexTrackerWebhook) -> List[NotificationRule]:
        """Find all notification rules that match the webhook event."""
        # Get all active rules
        result = await self.db.execute(
            select(NotificationRule)
            .options(selectinload(NotificationRule.group).selectinload(Group.users))
            .where(NotificationRule.is_active == True)
        )
        rules = result.scalars().all()
        
        matching_rules = []
        
        for rule in rules:
            if self._rule_matches_webhook(rule, webhook):
                matching_rules.append(rule)
        
        return matching_rules
    
    def _rule_matches_webhook(self, rule: NotificationRule, webhook: YandexTrackerWebhook) -> bool:
        """Check if a rule matches the webhook event."""
        # Check event type
        if rule.event_type and webhook.event:
            if rule.event_type != webhook.event:
                return False
        
        # Check queue
        if rule.queue_key and webhook.issue and webhook.issue.queue:
            if rule.queue_key != webhook.issue.queue.key:
                return False
        
        # Check priority
        if rule.priority and webhook.issue and webhook.issue.priority:
            if rule.priority != webhook.issue.priority.key:
                return False
        
        # Check issue type
        if rule.issue_type and webhook.issue and webhook.issue.type:
            if rule.issue_type != webhook.issue.type.key:
                return False
        
        # Check additional conditions from JSON
        if rule.conditions:
            for key, value in rule.conditions.items():
                if not self._check_condition(webhook, key, value):
                    return False
        
        return True
    
    def _check_condition(self, webhook: YandexTrackerWebhook, key: str, value: str) -> bool:
        """Check a single condition against the webhook."""
        # Map condition keys to webhook attributes
        webhook_dict = webhook.model_dump()
        
        # Handle nested keys like "issue.summary"
        keys = key.split(".")
        current = webhook_dict
        
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return True  # If key not found, don't filter
        
        if isinstance(current, str):
            return value.lower() in current.lower()
        
        return str(current) == str(value)
    
    async def get_users_for_rule(self, rule: NotificationRule) -> List[User]:
        """Get all users that should receive notifications for a rule."""
        if not rule.group_id:
            return []
        
        result = await self.db.execute(
            select(User)
            .join(User.groups)
            .where(Group.id == rule.group_id)
            .where(User.is_active == True)
            .where(User.notifications_enabled == True)
        )
        return list(result.scalars().all())
