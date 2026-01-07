from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models import Group, User
from app.schemas.group import GroupCreate, GroupUpdate


class GroupService:
    """Service for managing groups."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, group_id: int) -> Optional[Group]:
        """Get group by ID."""
        result = await self.db.execute(
            select(Group)
            .options(selectinload(Group.users))
            .options(selectinload(Group.notification_rules))
            .where(Group.id == group_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_name(self, name: str) -> Optional[Group]:
        """Get group by name."""
        result = await self.db.execute(
            select(Group).where(Group.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        page: int = 1,
        per_page: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> tuple[List[Group], int]:
        """Get all groups with pagination."""
        query = select(Group).options(selectinload(Group.users))
        count_query = select(func.count(Group.id))
        
        if search:
            search_filter = f"%{search}%"
            query = query.where(
                (Group.name.ilike(search_filter)) |
                (Group.description.ilike(search_filter))
            )
            count_query = count_query.where(
                (Group.name.ilike(search_filter)) |
                (Group.description.ilike(search_filter))
            )
        
        if is_active is not None:
            query = query.where(Group.is_active == is_active)
            count_query = count_query.where(Group.is_active == is_active)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated results
        query = query.order_by(Group.created_at.desc())
        query = query.offset((page - 1) * per_page).limit(per_page)
        
        result = await self.db.execute(query)
        groups = result.scalars().all()
        
        return list(groups), total
    
    async def create(self, group_data: GroupCreate) -> Group:
        """Create a new group."""
        group = Group(
            name=group_data.name,
            description=group_data.description,
            group_type=group_data.group_type,
        )
        self.db.add(group)
        await self.db.flush()
        
        # Add users if specified
        if group_data.user_ids:
            result = await self.db.execute(
                select(User).where(User.id.in_(group_data.user_ids))
            )
            users = result.scalars().all()
            group.users = list(users)
            await self.db.flush()
        
        await self.db.refresh(group)
        return group
    
    async def update(self, group_id: int, group_data: GroupUpdate) -> Optional[Group]:
        """Update an existing group."""
        group = await self.get_by_id(group_id)
        if not group:
            return None
        
        update_data = group_data.model_dump(exclude_unset=True)
        
        # Handle user_ids separately
        user_ids = update_data.pop("user_ids", None)
        
        for field, value in update_data.items():
            setattr(group, field, value)
        
        # Update users if specified
        if user_ids is not None:
            result = await self.db.execute(
                select(User).where(User.id.in_(user_ids))
            )
            users = result.scalars().all()
            group.users = list(users)
        
        await self.db.flush()
        await self.db.refresh(group)
        return group
    
    async def delete(self, group_id: int) -> bool:
        """Delete a group."""
        group = await self.get_by_id(group_id)
        if not group:
            return False
        
        await self.db.delete(group)
        return True
    
    async def add_user(self, group_id: int, user_id: int) -> bool:
        """Add a user to a group."""
        group = await self.get_by_id(group_id)
        if not group:
            return False
        
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False
        
        if user not in group.users:
            group.users.append(user)
            await self.db.flush()
        
        return True
    
    async def remove_user(self, group_id: int, user_id: int) -> bool:
        """Remove a user from a group."""
        group = await self.get_by_id(group_id)
        if not group:
            return False
        
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return False
        
        if user in group.users:
            group.users.remove(user)
            await self.db.flush()
        
        return True
    
    async def get_group_users(self, group_id: int) -> List[User]:
        """Get all users in a group."""
        group = await self.get_by_id(group_id)
        if not group:
            return []
        return list(group.users)
