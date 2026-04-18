# app/modules/menu_import/routes.py

import os
import uuid

from fastapi import APIRouter, UploadFile, HTTPException, File, status

from app.core.dependencies import DbSession, ManagerOrAbove
from app.modules.menu_import.schemas import ImportDraft, ImportPublishRequest
from app.modules.menu_import.service import build_draft, publish_draft

router = APIRouter(prefix="/menu/import", tags=["Menu Import"])

UPLOAD_DIR = "/tmp/menu_uploads"
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload", response_model=ImportDraft)
async def upload_menu_file(
    _:    ManagerOrAbove,
    file: UploadFile = File(...),
):
    """
    Stage 1: Upload a menu PDF or image.
    Returns a draft for user review — nothing is saved to DB yet.
    """
    ext = os.path.splitext(file.filename or "")[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type '{ext}'. Allowed: {ALLOWED_EXTENSIONS}",
        )

    # Read and check size
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 10MB limit",
        )

    # Safe filename — never use user-supplied filename directly
    safe_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)

    with open(file_path, "wb") as f:
        f.write(contents)

    try:
        draft = build_draft(file_path)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to process file: {str(e)}",
        )
    finally:
        # Clean up temp file regardless
        if os.path.exists(file_path):
            os.remove(file_path)

    return draft


@router.post("/publish", status_code=status.HTTP_201_CREATED)
def publish_imported_menu(
    data: ImportPublishRequest,
    db:   DbSession,
    _:    ManagerOrAbove,
):
    """
    Stage 2: User confirms the draft and publishes to the live menu.
    """
    try:
        published = publish_draft(data, db)
        return {"published_count": len(published), "items": published}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))