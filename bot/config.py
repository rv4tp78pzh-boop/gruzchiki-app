from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    bot_token: str = ""
    backend_base_url: str = "http://backend:8000"
    redis_url: str = "redis://localhost:6379/0"
    internal_api_key: str = ""
    miniapp_url: str = "http://localhost:5173"


settings = Settings()
