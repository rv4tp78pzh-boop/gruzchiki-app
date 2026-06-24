from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://gruzchiki:gruzchiki@localhost:5432/gruzchiki"
    redis_url: str = "redis://localhost:6379/0"

    bot_token: str = ""
    backend_base_url: str = "http://backend:8000"
    internal_api_key: str = ""

    payme_merchant_id: str = ""
    payme_key: str = ""

    click_merchant_id: str = ""
    click_service_id: str = ""
    click_secret_key: str = ""

    commission_rate: float = 0.15
    offer_timeout_seconds: int = 180
    offers_per_order: int = 5

    cors_origins: str = "*"


settings = Settings()
