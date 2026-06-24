from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Real-Time Auction Platform"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://auction_user:auction_pass@localhost:5432/auction_db"
    SYNC_DATABASE_URL: str = "postgresql://auction_user:auction_pass@localhost:5432/auction_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # JWT
    SECRET_KEY: str = "your-super-secret-key-change-in-production-min-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
