from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..core.config import settings

PROJECT_ROOT = Path(__file__).resolve().parents[4]
_db_url = settings.database_url
if _db_url.startswith("sqlite:///./"):
    relative = _db_url.replace("sqlite:///./", "", 1)
    db_path = (PROJECT_ROOT / relative).resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _db_url = f"sqlite:///{db_path}"

engine = create_engine(
    _db_url,
    connect_args={"check_same_thread": False} if _db_url.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from . import models  # noqa: F401
    from ..models import user as _user  # noqa: F401

    models.Base.metadata.create_all(bind=engine)
