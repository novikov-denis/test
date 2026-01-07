from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services import NotificationService
from app.schemas.notification_rule import (
    NotificationRuleCreate,
    NotificationRuleUpdate,
    NotificationRuleResponse,
    NotificationRuleListResponse,
)
from app.routers.auth import get_current_admin


router = APIRouter(prefix="/notification-rules", tags=["Notification Rules"])


@router.get("", response_model=NotificationRuleListResponse)
async def get_notification_rules(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    is_active: Optional[bool] = None,
    group_id: Optional[int] = None,
    event_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get all notification rules with pagination."""
    notification_service = NotificationService(db)
    rules, total = await notification_service.get_all(
        page=page,
        per_page=per_page,
        is_active=is_active,
        group_id=group_id,
        event_type=event_type,
    )
    
    return NotificationRuleListResponse(
        items=[
            NotificationRuleResponse(
                id=r.id,
                name=r.name,
                description=r.description,
                conditions=r.conditions,
                event_type=r.event_type,
                queue_key=r.queue_key,
                priority=r.priority,
                issue_type=r.issue_type,
                group_id=r.group_id,
                group_name=r.group.name if r.group else None,
                message_template=r.message_template,
                is_active=r.is_active,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rules
        ],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{rule_id}", response_model=NotificationRuleResponse)
async def get_notification_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get notification rule by ID."""
    notification_service = NotificationService(db)
    rule = await notification_service.get_by_id(rule_id)
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification rule not found",
        )
    
    return NotificationRuleResponse(
        id=rule.id,
        name=rule.name,
        description=rule.description,
        conditions=rule.conditions,
        event_type=rule.event_type,
        queue_key=rule.queue_key,
        priority=rule.priority,
        issue_type=rule.issue_type,
        group_id=rule.group_id,
        group_name=rule.group.name if rule.group else None,
        message_template=rule.message_template,
        is_active=rule.is_active,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.post("", response_model=NotificationRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_notification_rule(
    rule_data: NotificationRuleCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Create a new notification rule."""
    notification_service = NotificationService(db)
    rule = await notification_service.create(rule_data)
    
    return NotificationRuleResponse(
        id=rule.id,
        name=rule.name,
        description=rule.description,
        conditions=rule.conditions,
        event_type=rule.event_type,
        queue_key=rule.queue_key,
        priority=rule.priority,
        issue_type=rule.issue_type,
        group_id=rule.group_id,
        group_name=rule.group.name if rule.group else None,
        message_template=rule.message_template,
        is_active=rule.is_active,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.put("/{rule_id}", response_model=NotificationRuleResponse)
async def update_notification_rule(
    rule_id: int,
    rule_data: NotificationRuleUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Update a notification rule."""
    notification_service = NotificationService(db)
    rule = await notification_service.update(rule_id, rule_data)
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification rule not found",
        )
    
    return NotificationRuleResponse(
        id=rule.id,
        name=rule.name,
        description=rule.description,
        conditions=rule.conditions,
        event_type=rule.event_type,
        queue_key=rule.queue_key,
        priority=rule.priority,
        issue_type=rule.issue_type,
        group_id=rule.group_id,
        group_name=rule.group.name if rule.group else None,
        message_template=rule.message_template,
        is_active=rule.is_active,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Delete a notification rule."""
    notification_service = NotificationService(db)
    if not await notification_service.delete(rule_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification rule not found",
        )
