from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class NotificationRuleBase(BaseModel):
    name: str
    description: Optional[str] = None
    conditions: Dict[str, Any] = {}
    event_type: Optional[str] = None
    queue_key: Optional[str] = None
    priority: Optional[str] = None
    issue_type: Optional[str] = None
    message_template: Optional[str] = None


class NotificationRuleCreate(NotificationRuleBase):
    group_id: int


class NotificationRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[Dict[str, Any]] = None
    event_type: Optional[str] = None
    queue_key: Optional[str] = None
    priority: Optional[str] = None
    issue_type: Optional[str] = None
    group_id: Optional[int] = None
    message_template: Optional[str] = None
    is_active: Optional[bool] = None


class NotificationRuleResponse(NotificationRuleBase):
    id: int
    group_id: Optional[int] = None
    group_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class NotificationRuleListResponse(BaseModel):
    items: List[NotificationRuleResponse]
    total: int
    page: int
    per_page: int
