from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core import constants


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", env_ignore_empty=True)
    app_env: Literal["development", "test", "production"] = "production"
    database_url: str = "postgresql+asyncpg://chiller@db/chiller"
    session_expiry_hours: int = Field(8, gt=0)
    cookie_secure: bool = True
    allowed_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    ingestion_secret: SecretStr = SecretStr("")
    db_pool_size: int = Field(10, gt=0)
    db_max_overflow: int = Field(5, ge=0)
    batch_limit: int = Field(constants.MAX_BATCH_SIZE, ge=1, le=constants.MAX_BATCH_SIZE)
    weather_interval_minutes: int = Field(15, gt=0)
    weather_stale_minutes: int = Field(90, gt=0)
    weather_concurrency: int = Field(4, gt=0)
    data_quality_interval_minutes: int = Field(5, gt=0)
    data_quality_grace_minutes: int = Field(5, ge=0)
    future_skew_seconds: int = Field(300, ge=0)

    @model_validator(mode="after")
    def check_cookie(self):
        if self.app_env == "production" and not self.cookie_secure:
            raise ValueError("Production requires secure cookies")
        return self


settings = Settings()
