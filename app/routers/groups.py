from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services import GroupService
from app.schemas.group import GroupCreate, GroupUpdate, GroupResponse, GroupListResponse
from app.schemas.user import UserResponse
from app.routers.auth import get_current_admin


router = APIRouter(prefix="/groups", tags=["Groups"])


@router.get("", response_model=GroupListResponse)
async def get_groups(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get all groups with pagination."""
    group_service = GroupService(db)
    groups, total = await group_service.get_all(
        page=page,
        per_page=per_page,
        search=search,
        is_active=is_active,
    )
    
    return GroupListResponse(
        items=[
            GroupResponse(
                id=g.id,
                name=g.name,
                description=g.description,
                group_type=g.group_type,
                is_active=g.is_active,
                created_at=g.created_at,
                updated_at=g.updated_at,
                user_count=len(g.users) if g.users else 0,
            )
            for g in groups
        ],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{group_id}", response_model=GroupResponse)
async def get_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get group by ID."""
    group_service = GroupService(db)
    group = await group_service.get_by_id(group_id)
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        group_type=group.group_type,
        is_active=group.is_active,
        created_at=group.created_at,
        updated_at=group.updated_at,
        user_count=len(group.users) if group.users else 0,
    )


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    group_data: GroupCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Create a new group."""
    group_service = GroupService(db)
    
    # Check if group already exists
    existing = await group_service.get_by_name(group_data.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group with this name already exists",
        )
    
    group = await group_service.create(group_data)
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        group_type=group.group_type,
        is_active=group.is_active,
        created_at=group.created_at,
        updated_at=group.updated_at,
        user_count=len(group.users) if group.users else 0,
    )


@router.put("/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: int,
    group_data: GroupUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Update a group."""
    group_service = GroupService(db)
    group = await group_service.update(group_id, group_data)
    
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        group_type=group.group_type,
        is_active=group.is_active,
        created_at=group.created_at,
        updated_at=group.updated_at,
        user_count=len(group.users) if group.users else 0,
    )


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Delete a group."""
    group_service = GroupService(db)
    if not await group_service.delete(group_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group not found",
        )


@router.get("/{group_id}/users", response_model=List[UserResponse])
async def get_group_users(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get all users in a group."""
    group_service = GroupService(db)
    users = await group_service.get_group_users(group_id)
    
    return [
        UserResponse(
            id=u.id,
            telegram_id=u.telegram_id,
            username=u.username,
            first_name=u.first_name,
            last_name=u.last_name,
            role=u.role,
            is_active=u.is_active,
            notifications_enabled=u.notifications_enabled,
            created_at=u.created_at,
            updated_at=u.updated_at,
            group_ids=[g.id for g in u.groups],
        )
        for u in users
    ]


@router.post("/{group_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_user_to_group(
    group_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Add a user to a group."""
    group_service = GroupService(db)
    if not await group_service.add_user(group_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group or user not found",
        )


@router.delete("/{group_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_user_from_group(
    group_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Remove a user from a group."""
    group_service = GroupService(db)
    if not await group_service.remove_user(group_id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Group or user not found",
        )
