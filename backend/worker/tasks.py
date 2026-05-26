"""Celery tasks for transcription and proposal generation.

These tasks use synchronous SQLAlchemy sessions since Celery workers
run in a sync context (not asyncio).
"""

import logging
from uuid import UUID

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models.project import Project, ProjectStatus
from app.models.proposal import Proposal
from app.models.transcript import Transcript
from app.services.ai import generate_proposal, transcribe_audio
from app.services.storage import get_storage
from worker.celery_app import celery_app

logger = logging.getLogger(__name__)

settings = get_settings()

# Sync engine for Celery workers
sync_engine = create_engine(settings.DATABASE_URL_SYNC)

# Enable SQLite foreign keys for the sync engine
if settings.DATABASE_URL_SYNC.startswith("sqlite"):
    @event.listens_for(sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, connection_record):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

SyncSessionLocal = sessionmaker(bind=sync_engine)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def process_meeting(self, project_id: str):
    """Full pipeline: transcribe audio then generate proposal."""
    logger.info("Starting processing for project %s", project_id)
    try:
        _transcribe(project_id)
        _generate(project_id)
    except Exception as exc:
        logger.exception("Processing failed for project %s", project_id)
        # In eager/dev mode retries block the server — fail immediately
        if self.request.is_eager or self.request.retries >= self.max_retries:
            _mark_failed(project_id, str(exc))
            return
        _mark_failed(project_id, str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def generate_proposal_task(self, project_id: str):
    """Only the proposal generation step (for regeneration)."""
    logger.info("Regenerating proposal for project %s", project_id)
    try:
        _generate(project_id)
    except Exception as exc:
        logger.exception("Proposal generation failed for project %s", project_id)
        if self.request.is_eager or self.request.retries >= self.max_retries:
            _mark_failed(project_id, str(exc))
            return
        _mark_failed(project_id, str(exc))
        raise self.retry(exc=exc)


def _transcribe(project_id: str):
    with SyncSessionLocal() as db:
        project = db.execute(
            select(Project).where(Project.id == UUID(project_id))
        ).scalar_one()

        project.status = ProjectStatus.TRANSCRIBING
        db.commit()

        storage = get_storage()
        file_path = storage.get_path(project.stored_filename)

        result = transcribe_audio(file_path)

        # Upsert transcript
        existing = db.execute(
            select(Transcript).where(Transcript.project_id == project.id)
        ).scalar_one_or_none()

        if existing:
            existing.content = result["text"]
            existing.language = result.get("language")
            existing.duration_seconds = result.get("duration")
        else:
            transcript = Transcript(
                project_id=project.id,
                content=result["text"],
                language=result.get("language"),
                duration_seconds=result.get("duration"),
            )
            db.add(transcript)

        project.status = ProjectStatus.TRANSCRIBED
        db.commit()
        logger.info("Transcription complete for project %s", project_id)


def _generate(project_id: str):
    with SyncSessionLocal() as db:
        project = db.execute(
            select(Project).where(Project.id == UUID(project_id))
        ).scalar_one()

        transcript = db.execute(
            select(Transcript).where(Transcript.project_id == project.id)
        ).scalar_one()

        project.status = ProjectStatus.GENERATING_PROPOSAL
        db.commit()

        result = generate_proposal(transcript.content)

        # Upsert proposal
        existing = db.execute(
            select(Proposal).where(Proposal.project_id == project.id)
        ).scalar_one_or_none()

        if existing:
            existing.title = result["title"]
            existing.content_markdown = result["content_markdown"]
            existing.content_json = result.get("content_json")
        else:
            proposal = Proposal(
                project_id=project.id,
                title=result["title"],
                content_markdown=result["content_markdown"],
                content_json=result.get("content_json"),
            )
            db.add(proposal)

        project.title = result["title"]
        project.status = ProjectStatus.PROPOSAL_READY
        db.commit()
        logger.info("Proposal generated for project %s", project_id)


def _mark_failed(project_id: str, error_msg: str):
    with SyncSessionLocal() as db:
        project = db.execute(
            select(Project).where(Project.id == UUID(project_id))
        ).scalar_one_or_none()
        if project:
            project.status = ProjectStatus.FAILED
            project.error_message = error_msg[:2000]
            db.commit()
