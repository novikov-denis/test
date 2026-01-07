from typing import List, Optional
from datetime import datetime
from sqlmodel import Field, SQLModel, Relationship

class UserGroupLink(SQLModel, table=True):
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", primary_key=True)
    group_id: Optional[int] = Field(default=None, foreign_key="group.id", primary_key=True)

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    telegram_id: int = Field(unique=True, index=True)
    full_name: str
    username: Optional[str] = None
    is_admin: bool = Field(default=False)
    
    groups: List["Group"] = Relationship(back_populates="users", link_model=UserGroupLink)

class Group(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    
    users: List[User] = Relationship(back_populates="groups", link_model=UserGroupLink)
    rules: List["NotificationRule"] = Relationship(back_populates="group")

class RequestLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    payload: str  # Storing JSON as string for simplicity in SQLite
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = Field(default="received") # received, processed, error

class NotificationRule(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    condition_field: str # e.g. "queue", "type", "summary"
    condition_value: str # e.g. "CONTENT", "Bug", "Urgent"
    group_id: int = Field(foreign_key="group.id")
    
    group: Group = Relationship(back_populates="rules")
