from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql import func
from app.models import Admin
from app.config import settings
from app.schemas.auth import TokenData


class AuthService:
    """Service for authentication."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_admin_by_username(self, username: str) -> Optional[Admin]:
        """Get admin by username."""
        result = await self.db.execute(
            select(Admin).where(Admin.username == username)
        )
        return result.scalar_one_or_none()
    
    async def get_admin_by_id(self, admin_id: int) -> Optional[Admin]:
        """Get admin by ID."""
        result = await self.db.execute(
            select(Admin).where(Admin.id == admin_id)
        )
        return result.scalar_one_or_none()
    
    async def authenticate_admin(self, username: str, password: str) -> Optional[Admin]:
        """Authenticate admin user."""
        admin = await self.get_admin_by_username(username)
        if not admin:
            return None
        if not admin.verify_password(password):
            return None
        if not admin.is_active:
            return None
        
        # Update last login
        admin.last_login = func.now()
        await self.db.flush()
        
        return admin
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token."""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode,
            settings.admin_secret_key,
            algorithm=settings.jwt_algorithm,
        )
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[TokenData]:
        """Verify JWT token and return token data."""
        try:
            payload = jwt.decode(
                token,
                settings.admin_secret_key,
                algorithms=[settings.jwt_algorithm],
            )
            username: str = payload.get("sub")
            if username is None:
                return None
            return TokenData(username=username)
        except JWTError:
            return None
    
    async def create_admin(
        self,
        username: str,
        password: str,
        email: Optional[str] = None,
        is_superadmin: bool = False,
    ) -> Admin:
        """Create a new admin user."""
        admin = Admin(
            username=username,
            email=email,
            hashed_password=Admin.hash_password(password),
            is_superadmin=is_superadmin,
        )
        self.db.add(admin)
        await self.db.flush()
        await self.db.refresh(admin)
        return admin
    
    async def create_default_admin(self) -> Optional[Admin]:
        """Create default admin if not exists."""
        admin = await self.get_admin_by_username(settings.admin_username)
        if admin:
            return None
        
        return await self.create_admin(
            username=settings.admin_username,
            password=settings.admin_password,
            is_superadmin=True,
        )
    
    async def change_password(self, admin_id: int, new_password: str) -> bool:
        """Change admin password."""
        admin = await self.get_admin_by_id(admin_id)
        if not admin:
            return False
        
        admin.hashed_password = Admin.hash_password(new_password)
        await self.db.flush()
        return True
