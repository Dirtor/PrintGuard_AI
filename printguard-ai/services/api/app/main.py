import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from .api import routes_upload, routes_jobs, routes_predict, routes_webcam

app = FastAPI(title="PrintGuard AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_upload.router, prefix="/upload")
app.include_router(routes_jobs.router, prefix="/jobs")
app.include_router(routes_predict.router, prefix="/predict")
app.include_router(routes_webcam.router, prefix="/webcam")

@app.get("/")
def health_check():
    return {"status": "ok", "service": "PrintGuard AI API"}
