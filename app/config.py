from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Telegram Bot
    telegram_bot_token: str = ""
    
    # Database
    database_url: str = "sqlite+aiosqlite:///./tracker_bot.db"
    
    # Admin Interface
    admin_secret_key: str = "your_super_secret_key_here"
    admin_username: str = "admin"
    admin_password: str = "changeme"
    
    # Yandex Tracker
    yandex_tracker_org_id: Optional[str] = None
    yandex_tracker_oauth_token: Optional[str] = None
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Frontend URL (for CORS)
    frontend_url: str = "http://localhost:3000"
    
    # JWT Settings
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
