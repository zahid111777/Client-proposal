"""Pydantic schemas for proposals."""

from datetime import datetime

from pydantic import BaseModel, Field


class ProposalResponse(BaseModel):
    id: str
    project_id: str
    title: str
    content_markdown: str
    content_json: dict | None = None
    template: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProposalUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=500)
    content_markdown: str | None = None
    content_json: dict | None = None
