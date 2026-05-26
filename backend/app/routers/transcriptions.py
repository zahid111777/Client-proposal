"""Transcription routes — get transcript for a project, re-trigger transcription."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.project import Project, ProjectStatus
from app.models.transcript import Transcript
from app.models.user import User
from app.schemas.transcript import TranscriptResponse

router = APIRouter()


@router.get("/{project_id}", response_model=TranscriptResponse)
async def get_transcript(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    result = await db.execute(select(Transcript).where(Transcript.project_id == project.id))
    transcript = result.scalar_one_or_none()
    if not transcript:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not ready yet")
    return TranscriptResponse(
        id=str(transcript.id),
        project_id=str(transcript.project_id),
        content=transcript.content,
        language=transcript.language,
        duration_seconds=transcript.duration_seconds,
        created_at=transcript.created_at,
    )


@router.post("/{project_id}/retry", response_model=dict)
async def retry_transcription(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    if project.status not in (ProjectStatus.FAILED, ProjectStatus.UPLOADED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot retry transcription in status: {project.status}",
        )

    project.status = ProjectStatus.UPLOADED
    project.error_message = None
    await db.commit()

    from worker.tasks import process_meeting

    process_meeting.delay(str(project.id))

    return {"message": "Transcription restarted"}


async def _get_user_project(db: AsyncSession, user_id: UUID, project_id: UUID) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project
