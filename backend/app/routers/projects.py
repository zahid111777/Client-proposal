"""Project routes — list, detail, update, delete."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectListResponse, ProjectResponse, ProjectUpdate

router = APIRouter()


@router.get("/", response_model=ProjectListResponse)
async def list_projects(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    offset = (page - 1) * per_page
    count_q = select(func.count()).select_from(Project).where(Project.owner_id == current_user.id)
    total = (await db.execute(count_q)).scalar()

    q = (
        select(Project)
        .where(Project.owner_id == current_user.id)
        .order_by(Project.created_at.desc())
        .offset(offset)
        .limit(per_page)
    )
    result = await db.execute(q)
    projects = result.scalars().all()

    return ProjectListResponse(
        projects=[
            ProjectResponse(
                id=str(p.id),
                title=p.title,
                original_filename=p.original_filename,
                file_size=p.file_size,
                mime_type=p.mime_type,
                status=p.status,
                error_message=p.error_message,
                created_at=p.created_at,
                updated_at=p.updated_at,
            )
            for p in projects
        ],
        total=total,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    return ProjectResponse(
        id=str(project.id),
        title=project.title,
        original_filename=project.original_filename,
        file_size=project.file_size,
        mime_type=project.mime_type,
        status=project.status,
        error_message=project.error_message,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)
    if data.title is not None:
        project.title = data.title
    await db.commit()
    await db.refresh(project)
    return ProjectResponse(
        id=str(project.id),
        title=project.title,
        original_filename=project.original_filename,
        file_size=project.file_size,
        mime_type=project.mime_type,
        status=project.status,
        error_message=project.error_message,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = await _get_user_project(db, current_user.id, project_id)

    # Delete stored file
    from app.services.storage import get_storage

    storage = get_storage()
    await storage.delete(project.stored_filename)

    await db.delete(project)
    await db.commit()


async def _get_user_project(db: AsyncSession, user_id: UUID, project_id: UUID) -> Project:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project
