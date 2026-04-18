"""
Role: Import Controller Layer

This module defines the API routes related to the menu import process
(e.g., uploading files).
"""

from fastapi import APIRouter, UploadFile
import shutil
import os

from .service import process_menu

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
async def upload_menu(file: UploadFile):
    """
    Handles the file upload and initiates the menu processing pipeline.
    
    Args:
        file: The uploaded PDF or Image file.
        
    Returns:
        JSON response indicating status and processed data.
    """
    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = process_menu(file_path)

    return {
        "status": "processed",
        "data": result
    }