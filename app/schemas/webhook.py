from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class YandexTrackerUser(BaseModel):
    """Yandex Tracker user object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    display: Optional[str] = None
    login: Optional[str] = None
    
    class Config:
        extra = "allow"


class YandexTrackerQueue(BaseModel):
    """Yandex Tracker queue object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    key: Optional[str] = None
    display: Optional[str] = None
    
    class Config:
        extra = "allow"


class YandexTrackerStatus(BaseModel):
    """Yandex Tracker status object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    key: Optional[str] = None
    display: Optional[str] = None
    
    class Config:
        extra = "allow"


class YandexTrackerPriority(BaseModel):
    """Yandex Tracker priority object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    key: Optional[str] = None
    display: Optional[str] = None
    
    class Config:
        extra = "allow"


class YandexTrackerType(BaseModel):
    """Yandex Tracker issue type object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    key: Optional[str] = None
    display: Optional[str] = None
    
    class Config:
        extra = "allow"


class YandexTrackerIssue(BaseModel):
    """Yandex Tracker issue object."""
    self_url: Optional[str] = None
    id: Optional[str] = None
    key: Optional[str] = None
    display: Optional[str] = None
    summary: Optional[str] = None
    description: Optional[str] = None
    queue: Optional[YandexTrackerQueue] = None
    status: Optional[YandexTrackerStatus] = None
    priority: Optional[YandexTrackerPriority] = None
    type: Optional[YandexTrackerType] = None
    createdBy: Optional[YandexTrackerUser] = None
    assignee: Optional[YandexTrackerUser] = None
    
    class Config:
        extra = "allow"


class YandexTrackerWebhook(BaseModel):
    """
    Yandex Tracker webhook payload.
    
    Event types:
    - issue.created - New issue created
    - issue.updated - Issue updated
    - issue.deleted - Issue deleted
    - comment.created - Comment added
    - comment.updated - Comment updated
    - comment.deleted - Comment deleted
    """
    
    # Event information
    event: Optional[str] = None  # Event type
    
    # Issue information
    issue: Optional[YandexTrackerIssue] = None
    
    # Updated fields (for issue.updated events)
    updatedFields: Optional[List[Dict[str, Any]]] = None
    
    # Comment information (for comment events)
    comment: Optional[Dict[str, Any]] = None
    
    # User who triggered the event
    updatedBy: Optional[YandexTrackerUser] = None
    
    class Config:
        extra = "allow"
