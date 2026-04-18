from fastapi import APIRouter, UploadFile
import shutil
import os

from .service import process_menu

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_menu(file: UploadFile):
    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = process_menu(file_path)

    return {
        "status": "processed",
        "data": result
    }