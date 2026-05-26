"""Pydantic schemas for projects."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.project import ProjectStatus


class ProjectCreate(BaseModel):
    title: str = Field(default="Untitled Project", max_length=500)


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=500)


class ProjectResponse(BaseModel):
    id: str
    title: str
    original_filename: str
    file_size: int
    mime_type: str
    status: ProjectStatus
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    projects: list[ProjectResponse]
    total: int
