from fastapi import FastAPI

from .api import routes_upload, routes_jobs, routes_predict, routes_webcam

app = FastAPI(title="PrintGuard AI API")

app.include_router(routes_upload.router, prefix="/upload")
app.include_router(routes_jobs.router, prefix="/jobs")
app.include_router(routes_predict.router, prefix="/predict")
app.include_router(routes_webcam.router, prefix="/webcam")

@app.get("/")
def health_check():
    return {"status": "ok", "service": "PrintGuard AI API"}
