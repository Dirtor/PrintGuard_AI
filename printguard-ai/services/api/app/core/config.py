import sys
from pathlib import Path

from pydantic import BaseSettings

_root = Path(__file__).resolve().parents[4]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from services.ml.paths import MODEL_PATH


class Settings(BaseSettings):
    app_name: str = "PrintGuard AI API"
    database_url: str = "sqlite:///./data/printguard.db"
    secret_key: str = "CHANGE_ME"
    algorithm: str = "HS256"
    model_path: str = str(MODEL_PATH)


settings = Settings()
