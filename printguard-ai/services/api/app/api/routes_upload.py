from fastapi import APIRouter, UploadFile, File

router = APIRouter()

@router.post("/")
async def upload_model(file: UploadFile = File(...)):
    return {"message": "Upload endpoint placeholder", "filename": file.filename}
