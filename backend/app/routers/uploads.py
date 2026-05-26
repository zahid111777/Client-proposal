"""File upload route — accepts audio/video, stores it, creates a project, kicks off processing."""

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.project import Project, ProjectStatus
from app.models.user import User
from app.schemas.project import ProjectResponse
from app.services.storage import get_storage

logger = logging.getLogger(__name__)

settings = get_settings()

ALLOWED_MIME_TYPES = {
    "audio/mpeg",
    "audio/wav",
    "audio/x-wav",
    "audio/mp3",
    "video/mp4",
    "video/mpeg",
    "audio/mp4",
    "audio/x-m4a",
}

router = APIRouter()


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def upload_meeting(
    file: UploadFile = File(...),
    title: str = Form(default="Untitled Project"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    logger.info("Upload started: file=%s, user=%s", file.filename, current_user.id)

    # Validate mime type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {file.content_type}. Allowed: MP3, WAV, MP4",
        )

    # Read and check size
    contents = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    # Store file
    storage = get_storage()
    stored_name, file_url = await storage.upload(contents, file.filename)

    # Create project record
    project = Project(
        owner_id=current_user.id,
        title=title,
        original_filename=file.filename,
        stored_filename=stored_name,
        file_url=file_url,
        file_size=len(contents),
        mime_type=file.content_type,
        status=ProjectStatus.UPLOADED,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    # Dispatch processing task
    # In eager mode (.delay runs synchronously), use FastAPI BackgroundTasks
    # so the response is returned first and errors don't crash the upload.
    from worker.tasks import process_meeting

    def _run_pipeline(pid: str):
        try:
            process_meeting.delay(pid)
        except Exception:
            logger.exception("Pipeline failed for project %s", pid)

    background_tasks.add_task(_run_pipeline, str(project.id))

    return ProjectResponse(
        id=str(project.id),
        title=project.title,
        original_filename=project.original_filename,
        file_size=project.file_size,
        mime_type=project.mime_type,
        status=project.status,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )
