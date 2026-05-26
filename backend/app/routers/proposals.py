"""Proposal routes — get, update, regenerate, export PDF."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.project import Project, ProjectStatus
from app.models.proposal import Proposal
from app.models.transcript import Transcript
from app.models.user import User
from app.schemas.proposal import ProposalResponse, ProposalUpdate

router = APIRouter()


@router.get("/{project_id}", response_model=ProposalResponse)
async def get_proposal(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    result = await db.execute(select(Proposal).where(Proposal.project_id == project.id))
    proposal = result.scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not generated yet")
    return ProposalResponse(
        id=str(proposal.id),
        project_id=str(proposal.project_id),
        title=proposal.title,
        content_markdown=proposal.content_markdown,
        content_json=proposal.content_json,
        template=proposal.template,
        created_at=proposal.created_at,
        updated_at=proposal.updated_at,
    )


@router.patch("/{project_id}", response_model=ProposalResponse)
async def update_proposal(
    project_id: UUID,
    data: ProposalUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    result = await db.execute(select(Proposal).where(Proposal.project_id == project.id))
    proposal = result.scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found")

    if data.title is not None:
        proposal.title = data.title
    if data.content_markdown is not None:
        proposal.content_markdown = data.content_markdown
    if data.content_json is not None:
        proposal.content_json = data.content_json

    await db.commit()
    await db.refresh(proposal)
    return ProposalResponse(
        id=str(proposal.id),
        project_id=str(proposal.project_id),
        title=proposal.title,
        content_markdown=proposal.content_markdown,
        content_json=proposal.content_json,
        template=proposal.template,
        created_at=proposal.created_at,
        updated_at=proposal.updated_at,
    )


@router.post("/{project_id}/regenerate", response_model=dict)
async def regenerate_proposal(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    # Ensure transcript exists
    result = await db.execute(select(Transcript).where(Transcript.project_id == project.id))
    transcript = result.scalar_one_or_none()
    if not transcript:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No transcript available — transcribe first")

    # Delete existing proposal
    prop_result = await db.execute(select(Proposal).where(Proposal.project_id == project.id))
    existing = prop_result.scalar_one_or_none()
    if existing:
        await db.delete(existing)

    project.status = ProjectStatus.TRANSCRIBED
    project.error_message = None
    await db.commit()

    from worker.tasks import generate_proposal_task

    generate_proposal_task.delay(str(project.id))
    return {"message": "Proposal regeneration started"}


@router.get("/{project_id}/pdf")
async def export_proposal_pdf(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    result = await db.execute(select(Proposal).where(Proposal.project_id == project.id))
    proposal = result.scalar_one_or_none()
    if not proposal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not generated yet")

    from io import BytesIO
    from app.services.pdf import proposal_to_pdf

    pdf_bytes = proposal_to_pdf(proposal.title, proposal.content_markdown)
    filename = f"{proposal.title.replace(' ', '_')}_Proposal.pdf"

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def _get_user_project(db: AsyncSession, user_id: UUID, project_id: UUID) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project
