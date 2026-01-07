from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services import TrackerService
from app.schemas.tracker_request import (
    TrackerRequestResponse,
    TrackerRequestListResponse,
    TrackerRequestStats,
)
from app.routers.auth import get_current_admin


router = APIRouter(prefix="/tracker-requests", tags=["Tracker Requests"])


@router.get("", response_model=TrackerRequestListResponse)
async def get_tracker_requests(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    event_type: Optional[str] = None,
    queue_key: Optional[str] = None,
    is_processed: Optional[bool] = None,
    issue_key: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get all tracker requests with pagination."""
    tracker_service = TrackerService(db)
    requests, total = await tracker_service.get_all(
        page=page,
        per_page=per_page,
        event_type=event_type,
        queue_key=queue_key,
        is_processed=is_processed,
        issue_key=issue_key,
    )
    
    return TrackerRequestListResponse(
        items=[
            TrackerRequestResponse(
                id=r.id,
                event_type=r.event_type,
                issue_key=r.issue_key,
                issue_summary=r.issue_summary,
                issue_description=r.issue_description,
                issue_type=r.issue_type,
                issue_priority=r.issue_priority,
                issue_status=r.issue_status,
                queue_key=r.queue_key,
                queue_name=r.queue_name,
                author_login=r.author_login,
                assignee_login=r.assignee_login,
                raw_payload=r.raw_payload,
                is_processed=r.is_processed,
                notifications_sent=r.notifications_sent,
                processing_error=r.processing_error,
                received_at=r.received_at,
                processed_at=r.processed_at,
            )
            for r in requests
        ],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/stats", response_model=TrackerRequestStats)
async def get_tracker_stats(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get statistics about tracker requests."""
    tracker_service = TrackerService(db)
    return await tracker_service.get_stats()


@router.get("/{request_id}", response_model=TrackerRequestResponse)
async def get_tracker_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get tracker request by ID."""
    tracker_service = TrackerService(db)
    request = await tracker_service.get_by_id(request_id)
    
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracker request not found",
        )
    
    return TrackerRequestResponse(
        id=request.id,
        event_type=request.event_type,
        issue_key=request.issue_key,
        issue_summary=request.issue_summary,
        issue_description=request.issue_description,
        issue_type=request.issue_type,
        issue_priority=request.issue_priority,
        issue_status=request.issue_status,
        queue_key=request.queue_key,
        queue_name=request.queue_name,
        author_login=request.author_login,
        assignee_login=request.assignee_login,
        raw_payload=request.raw_payload,
        is_processed=request.is_processed,
        notifications_sent=request.notifications_sent,
        processing_error=request.processing_error,
        received_at=request.received_at,
        processed_at=request.processed_at,
    )


@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tracker_request(
    request_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Delete a tracker request."""
    tracker_service = TrackerService(db)
    if not await tracker_service.delete(request_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tracker request not found",
        )


@router.delete("/cleanup/old", status_code=status.HTTP_200_OK)
async def cleanup_old_requests(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Delete tracker requests older than specified days."""
    tracker_service = TrackerService(db)
    count = await tracker_service.delete_old_requests(days)
    return {"deleted": count}
