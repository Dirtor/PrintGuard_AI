import os
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

router = APIRouter()

UPLOAD_DIR = Path(__file__).resolve().parents[4] / "storage" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/")
async def upload_model(file: UploadFile = File(...)):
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
    }
