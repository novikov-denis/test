from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class GroupBase(BaseModel):
    name: str
    description: Optional[str] = None
    group_type: Optional[str] = None


class GroupCreate(GroupBase):
    user_ids: List[int] = []


class GroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    group_type: Optional[str] = None
    is_active: Optional[bool] = None
    user_ids: Optional[List[int]] = None


class GroupResponse(GroupBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    user_count: int = 0
    
    class Config:
        from_attributes = True


class GroupListResponse(BaseModel):
    items: List[GroupResponse]
    total: int
    page: int
    per_page: int
