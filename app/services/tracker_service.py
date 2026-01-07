from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import TrackerRequest
from app.schemas.webhook import YandexTrackerWebhook
from app.schemas.tracker_request import TrackerRequestStats


class TrackerService:
    """Service for managing Yandex Tracker requests."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, request_id: int) -> Optional[TrackerRequest]:
        """Get tracker request by ID."""
        result = await self.db.execute(
            select(TrackerRequest).where(TrackerRequest.id == request_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        page: int = 1,
        per_page: int = 20,
        event_type: Optional[str] = None,
        queue_key: Optional[str] = None,
        is_processed: Optional[bool] = None,
        issue_key: Optional[str] = None,
    ) -> tuple[List[TrackerRequest], int]:
        """Get all tracker requests with pagination."""
        query = select(TrackerRequest)
        count_query = select(func.count(TrackerRequest.id))
        
        if event_type:
            query = query.where(TrackerRequest.event_type == event_type)
            count_query = count_query.where(TrackerRequest.event_type == event_type)
        
        if queue_key:
            query = query.where(TrackerRequest.queue_key == queue_key)
            count_query = count_query.where(TrackerRequest.queue_key == queue_key)
        
        if is_processed is not None:
            query = query.where(TrackerRequest.is_processed == is_processed)
            count_query = count_query.where(TrackerRequest.is_processed == is_processed)
        
        if issue_key:
            query = query.where(TrackerRequest.issue_key.ilike(f"%{issue_key}%"))
            count_query = count_query.where(TrackerRequest.issue_key.ilike(f"%{issue_key}%"))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated results
        query = query.order_by(TrackerRequest.received_at.desc())
        query = query.offset((page - 1) * per_page).limit(per_page)
        
        result = await self.db.execute(query)
        requests = result.scalars().all()
        
        return list(requests), total
    
    async def create_from_webhook(self, webhook: YandexTrackerWebhook, raw_payload: Dict[str, Any]) -> TrackerRequest:
        """Create a tracker request from webhook data."""
        tracker_request = TrackerRequest(
            event_type=webhook.event,
            raw_payload=raw_payload,
        )
        
        # Extract issue information
        if webhook.issue:
            tracker_request.issue_key = webhook.issue.key
            tracker_request.issue_summary = webhook.issue.summary
            tracker_request.issue_description = webhook.issue.description
            
            if webhook.issue.type:
                tracker_request.issue_type = webhook.issue.type.display or webhook.issue.type.key
            
            if webhook.issue.priority:
                tracker_request.issue_priority = webhook.issue.priority.display or webhook.issue.priority.key
            
            if webhook.issue.status:
                tracker_request.issue_status = webhook.issue.status.display or webhook.issue.status.key
            
            if webhook.issue.queue:
                tracker_request.queue_key = webhook.issue.queue.key
                tracker_request.queue_name = webhook.issue.queue.display
            
            if webhook.issue.createdBy:
                tracker_request.author_login = webhook.issue.createdBy.login or webhook.issue.createdBy.display
            
            if webhook.issue.assignee:
                tracker_request.assignee_login = webhook.issue.assignee.login or webhook.issue.assignee.display
        
        self.db.add(tracker_request)
        await self.db.flush()
        await self.db.refresh(tracker_request)
        return tracker_request
    
    async def mark_processed(
        self,
        request_id: int,
        notifications_sent: int = 0,
        error: Optional[str] = None,
    ) -> Optional[TrackerRequest]:
        """Mark a tracker request as processed."""
        request = await self.get_by_id(request_id)
        if not request:
            return None
        
        request.is_processed = True
        request.processed_at = datetime.utcnow()
        request.notifications_sent = notifications_sent
        if error:
            request.processing_error = error
        
        await self.db.flush()
        await self.db.refresh(request)
        return request
    
    async def get_stats(self) -> TrackerRequestStats:
        """Get statistics about tracker requests."""
        # Total requests
        total_result = await self.db.execute(select(func.count(TrackerRequest.id)))
        total_requests = total_result.scalar() or 0
        
        # Processed requests
        processed_result = await self.db.execute(
            select(func.count(TrackerRequest.id))
            .where(TrackerRequest.is_processed == True)
            .where(TrackerRequest.processing_error.is_(None))
        )
        processed_requests = processed_result.scalar() or 0
        
        # Failed requests
        failed_result = await self.db.execute(
            select(func.count(TrackerRequest.id))
            .where(TrackerRequest.processing_error.isnot(None))
        )
        failed_requests = failed_result.scalar() or 0
        
        # Total notifications sent
        notifications_result = await self.db.execute(
            select(func.sum(TrackerRequest.notifications_sent))
        )
        total_notifications_sent = notifications_result.scalar() or 0
        
        # Requests by event type
        event_type_result = await self.db.execute(
            select(TrackerRequest.event_type, func.count(TrackerRequest.id))
            .group_by(TrackerRequest.event_type)
        )
        requests_by_event_type = {
            row[0] or "unknown": row[1]
            for row in event_type_result.all()
        }
        
        # Requests by queue
        queue_result = await self.db.execute(
            select(TrackerRequest.queue_key, func.count(TrackerRequest.id))
            .group_by(TrackerRequest.queue_key)
        )
        requests_by_queue = {
            row[0] or "unknown": row[1]
            for row in queue_result.all()
        }
        
        return TrackerRequestStats(
            total_requests=total_requests,
            processed_requests=processed_requests,
            failed_requests=failed_requests,
            total_notifications_sent=total_notifications_sent,
            requests_by_event_type=requests_by_event_type,
            requests_by_queue=requests_by_queue,
        )
    
    async def delete(self, request_id: int) -> bool:
        """Delete a tracker request."""
        request = await self.get_by_id(request_id)
        if not request:
            return False
        
        await self.db.delete(request)
        return True
    
    async def delete_old_requests(self, days: int = 30) -> int:
        """Delete tracker requests older than specified days."""
        from datetime import timedelta
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        result = await self.db.execute(
            select(TrackerRequest)
            .where(TrackerRequest.received_at < cutoff_date)
        )
        old_requests = result.scalars().all()
        
        count = len(old_requests)
        for request in old_requests:
            await self.db.delete(request)
        
        return count
