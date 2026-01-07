from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class TrackerRequestResponse(BaseModel):
    id: int
    event_type: Optional[str] = None
    issue_key: Optional[str] = None
    issue_summary: Optional[str] = None
    issue_description: Optional[str] = None
    issue_type: Optional[str] = None
    issue_priority: Optional[str] = None
    issue_status: Optional[str] = None
    queue_key: Optional[str] = None
    queue_name: Optional[str] = None
    author_login: Optional[str] = None
    assignee_login: Optional[str] = None
    raw_payload: Optional[Dict[str, Any]] = None
    is_processed: bool
    notifications_sent: int
    processing_error: Optional[str] = None
    received_at: datetime
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TrackerRequestListResponse(BaseModel):
    items: List[TrackerRequestResponse]
    total: int
    page: int
    per_page: int


class TrackerRequestStats(BaseModel):
    total_requests: int
    processed_requests: int
    failed_requests: int
    total_notifications_sent: int
    requests_by_event_type: Dict[str, int]
    requests_by_queue: Dict[str, int]
