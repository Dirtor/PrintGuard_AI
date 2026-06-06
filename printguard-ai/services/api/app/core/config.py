from pydantic import BaseSettings


class Settings(BaseSettings):
    app_name: str = "PrintGuard AI API"
    database_url: str = "sqlite:///./data/printguard.db"
    secret_key: str = "CHANGE_ME"
    algorithm: str = "HS256"


settings = Settings()
