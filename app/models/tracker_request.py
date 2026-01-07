from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Boolean
from sqlalchemy.sql import func
from app.database import Base


class TrackerRequest(Base):
    """Model for storing incoming Yandex Tracker webhook requests."""
    
    __tablename__ = "tracker_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Request metadata
    event_type = Column(String(100), nullable=True, index=True)
    
    # Issue information
    issue_key = Column(String(50), nullable=True, index=True)
    issue_summary = Column(String(500), nullable=True)
    issue_description = Column(Text, nullable=True)
    issue_type = Column(String(100), nullable=True)
    issue_priority = Column(String(50), nullable=True)
    issue_status = Column(String(100), nullable=True)
    
    # Queue information
    queue_key = Column(String(50), nullable=True, index=True)
    queue_name = Column(String(255), nullable=True)
    
    # Author/Assignee information
    author_login = Column(String(255), nullable=True)
    assignee_login = Column(String(255), nullable=True)
    
    # Raw webhook payload
    raw_payload = Column(JSON, nullable=True)
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    notifications_sent = Column(Integer, default=0)
    processing_error = Column(Text, nullable=True)
    
    # Timestamps
    received_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<TrackerRequest(id={self.id}, issue_key={self.issue_key}, event_type={self.event_type})>"
