from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    celery_broker_url: str
    celery_result_backend: str
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    secret_key: str
    debug: bool = False
    feed_update_interval: int = 900  # 15 minutes
    max_articles_per_feed: int = 1000

    class Config:
        env_file = ".env"


settings = Settings()