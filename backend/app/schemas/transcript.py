"""Pydantic schemas for transcripts."""

from datetime import datetime

from pydantic import BaseModel


class TranscriptResponse(BaseModel):
    id: str
    project_id: str
    content: str
    language: str | None = None
    duration_seconds: float | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
