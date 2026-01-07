from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services import UserService
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserListResponse
from app.routers.auth import get_current_admin


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=UserListResponse)
async def get_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get all users with pagination."""
    user_service = UserService(db)
    users, total = await user_service.get_all(
        page=page,
        per_page=per_page,
        search=search,
        is_active=is_active,
    )
    
    return UserListResponse(
        items=[
            UserResponse(
                **{
                    "id": u.id,
                    "telegram_id": u.telegram_id,
                    "username": u.username,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                    "role": u.role,
                    "is_active": u.is_active,
                    "notifications_enabled": u.notifications_enabled,
                    "created_at": u.created_at,
                    "updated_at": u.updated_at,
                    "group_ids": [g.id for g in u.groups],
                }
            )
            for u in users
        ],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Get user by ID."""
    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return UserResponse(
        id=user.id,
        telegram_id=user.telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        is_active=user.is_active,
        notifications_enabled=user.notifications_enabled,
        created_at=user.created_at,
        updated_at=user.updated_at,
        group_ids=[g.id for g in user.groups],
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Create a new user."""
    user_service = UserService(db)
    
    # Check if user already exists
    existing = await user_service.get_by_telegram_id(user_data.telegram_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this Telegram ID already exists",
        )
    
    user = await user_service.create(user_data)
    
    return UserResponse(
        id=user.id,
        telegram_id=user.telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        is_active=user.is_active,
        notifications_enabled=user.notifications_enabled,
        created_at=user.created_at,
        updated_at=user.updated_at,
        group_ids=[],
    )


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Update a user."""
    user_service = UserService(db)
    user = await user_service.update(user_id, user_data)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    return UserResponse(
        id=user.id,
        telegram_id=user.telegram_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        is_active=user.is_active,
        notifications_enabled=user.notifications_enabled,
        created_at=user.created_at,
        updated_at=user.updated_at,
        group_ids=[g.id for g in user.groups],
    )


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Delete a user."""
    user_service = UserService(db)
    if not await user_service.delete(user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )


@router.post("/{user_id}/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def add_user_to_group(
    user_id: int,
    group_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Add user to a group."""
    user_service = UserService(db)
    if not await user_service.add_to_group(user_id, group_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User or group not found",
        )


@router.delete("/{user_id}/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_user_from_group(
    user_id: int,
    group_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(get_current_admin),
):
    """Remove user from a group."""
    user_service = UserService(db)
    if not await user_service.remove_from_group(user_id, group_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User or group not found",
        )
