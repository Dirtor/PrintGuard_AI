from fastapi import APIRouter

router = APIRouter()

@router.post("/")
def webcam_frame():
    return {"message": "Webcam endpoint placeholder"}
