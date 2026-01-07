from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models import User, Group
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    """Service for managing users."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.groups))
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Get user by Telegram ID."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.groups))
            .where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all(
        self,
        page: int = 1,
        per_page: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> tuple[List[User], int]:
        """Get all users with pagination."""
        query = select(User).options(selectinload(User.groups))
        count_query = select(func.count(User.id))
        
        if search:
            search_filter = f"%{search}%"
            query = query.where(
                (User.username.ilike(search_filter)) |
                (User.first_name.ilike(search_filter)) |
                (User.last_name.ilike(search_filter))
            )
            count_query = count_query.where(
                (User.username.ilike(search_filter)) |
                (User.first_name.ilike(search_filter)) |
                (User.last_name.ilike(search_filter))
            )
        
        if is_active is not None:
            query = query.where(User.is_active == is_active)
            count_query = count_query.where(User.is_active == is_active)
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated results
        query = query.order_by(User.created_at.desc())
        query = query.offset((page - 1) * per_page).limit(per_page)
        
        result = await self.db.execute(query)
        users = result.scalars().all()
        
        return list(users), total
    
    async def create(self, user_data: UserCreate) -> User:
        """Create a new user."""
        user = User(
            telegram_id=user_data.telegram_id,
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            role=user_data.role,
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)
        return user
    
    async def update(self, user_id: int, user_data: UserUpdate) -> Optional[User]:
        """Update an existing user."""
        user = await self.get_by_id(user_id)
        if not user:
            return None
        
        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)
        
        await self.db.flush()
        await self.db.refresh(user)
        return user
    
    async def delete(self, user_id: int) -> bool:
        """Delete a user."""
        user = await self.get_by_id(user_id)
        if not user:
            return False
        
        await self.db.delete(user)
        return True
    
    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> tuple[User, bool]:
        """Get existing user or create a new one."""
        user = await self.get_by_telegram_id(telegram_id)
        if user:
            # Update user info if changed
            updated = False
            if username and user.username != username:
                user.username = username
                updated = True
            if first_name and user.first_name != first_name:
                user.first_name = first_name
                updated = True
            if last_name and user.last_name != last_name:
                user.last_name = last_name
                updated = True
            
            if updated:
                await self.db.flush()
            
            return user, False
        
        # Create new user
        user_data = UserCreate(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        user = await self.create(user_data)
        return user, True
    
    async def add_to_group(self, user_id: int, group_id: int) -> bool:
        """Add user to a group."""
        user = await self.get_by_id(user_id)
        if not user:
            return False
        
        result = await self.db.execute(
            select(Group).where(Group.id == group_id)
        )
        group = result.scalar_one_or_none()
        if not group:
            return False
        
        if group not in user.groups:
            user.groups.append(group)
            await self.db.flush()
        
        return True
    
    async def remove_from_group(self, user_id: int, group_id: int) -> bool:
        """Remove user from a group."""
        user = await self.get_by_id(user_id)
        if not user:
            return False
        
        result = await self.db.execute(
            select(Group).where(Group.id == group_id)
        )
        group = result.scalar_one_or_none()
        if not group:
            return False
        
        if group in user.groups:
            user.groups.remove(group)
            await self.db.flush()
        
        return True
    
    async def get_users_by_group(self, group_id: int) -> List[User]:
        """Get all users in a group."""
        result = await self.db.execute(
            select(User)
            .join(User.groups)
            .where(Group.id == group_id)
            .where(User.is_active == True)
            .where(User.notifications_enabled == True)
        )
        return list(result.scalars().all())
