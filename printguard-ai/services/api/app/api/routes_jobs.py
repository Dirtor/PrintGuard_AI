from fastapi import APIRouter, HTTPException

from ..core.config import settings
from ..schemas.predict import JobResponse
from ..services.job_store import job_store

router = APIRouter()


@router.get("/")
def list_jobs():
    if not settings.expose_job_listing:
        raise HTTPException(status_code=404, detail="Not found")
    jobs = job_store.list_jobs()
    return {"jobs": jobs, "count": len(jobs)}


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str):
    job = job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job not found: {job_id}")
    return JobResponse(**job)
