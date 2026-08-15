import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ..models.user import User
from .deps import get_current_user

router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parents[4] / "storage" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/")
async def upload_model(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    filename = os.path.basename(file.filename)
    if not filename:
        raise HTTPException(status_code=400, detail="File must have a valid filename")

    destination = UPLOAD_DIR / filename
    counter = 1
    while destination.exists():
        stem = destination.stem
        suffix = destination.suffix
        destination = UPLOAD_DIR / f"{stem}-{counter}{suffix}"
        counter += 1

    contents = await file.read()
    destination.write_bytes(contents)

    return {
        "message": "Upload successful",
        "filename": filename,
        "saved_path": str(destination.relative_to(Path(__file__).resolve().parents[4])),
        "user": current_user.username,
    }
