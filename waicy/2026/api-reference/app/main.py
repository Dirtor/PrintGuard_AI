import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from .api import (
    routes_auth,
    routes_upload,
    routes_jobs,
    routes_predict,
    routes_webcam,
    routes_printers,
)
from .core.config import settings
from .db import init_db

app = FastAPI(title="PrintGuard AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router, prefix="/auth", tags=["auth"])
app.include_router(routes_upload.router, prefix="/upload")
app.include_router(routes_jobs.router, prefix="/jobs")
app.include_router(routes_predict.router, prefix="/predict")
app.include_router(routes_webcam.router, prefix="/webcam")
app.include_router(routes_printers.router, prefix="/printers")


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def health_check():
    return {"status": "ok", "service": "PrintGuard AI API"}
