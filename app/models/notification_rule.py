from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class NotificationRule(Base):
    """Notification rule model for defining when and to whom notifications are sent."""
    
    __tablename__ = "notification_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(String(500), nullable=True)
    
    # Rule conditions (JSON format for flexibility)
    # Example: {"event_type": "issue.created", "queue": "SUPPORT", "priority": "critical"}
    conditions = Column(JSON, nullable=False, default=dict)
    
    # Event types this rule applies to
    # e.g., "issue.created", "issue.updated", "comment.created"
    event_type = Column(String(100), nullable=True)
    
    # Queue filter (Yandex Tracker queue key)
    queue_key = Column(String(50), nullable=True)
    
    # Priority filter
    priority = Column(String(50), nullable=True)
    
    # Issue type filter
    issue_type = Column(String(100), nullable=True)
    
    # Target group for notifications
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=True)
    
    # Custom message template
    message_template = Column(Text, nullable=True)
    
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    group = relationship("Group", back_populates="notification_rules")
    
    def __repr__(self):
        return f"<NotificationRule(id={self.id}, name={self.name}, group_id={self.group_id})>"
