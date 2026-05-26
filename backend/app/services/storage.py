"""File storage service — local filesystem or AWS S3."""

import uuid
from pathlib import Path

from app.config import get_settings

settings = get_settings()


class LocalStorage:
    def __init__(self):
        self.base_path = Path(settings.LOCAL_STORAGE_PATH)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def upload(self, file_bytes: bytes, original_filename: str) -> tuple[str, str]:
        ext = Path(original_filename).suffix
        stored_name = f"{uuid.uuid4().hex}{ext}"
        file_path = self.base_path / stored_name
        file_path.write_bytes(file_bytes)
        return stored_name, str(file_path)

    async def delete(self, stored_filename: str) -> None:
        file_path = self.base_path / stored_filename
        if file_path.exists():
            file_path.unlink()

    def get_path(self, stored_filename: str) -> str:
        return str(self.base_path / stored_filename)


class S3Storage:
    def __init__(self):
        import boto3

        self.client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION,
        )
        self.bucket = settings.AWS_S3_BUCKET

    async def upload(self, file_bytes: bytes, original_filename: str) -> tuple[str, str]:
        ext = Path(original_filename).suffix
        stored_name = f"uploads/{uuid.uuid4().hex}{ext}"
        self.client.put_object(Bucket=self.bucket, Key=stored_name, Body=file_bytes)
        file_url = f"https://{self.bucket}.s3.{settings.AWS_S3_REGION}.amazonaws.com/{stored_name}"
        return stored_name, file_url

    async def delete(self, stored_filename: str) -> None:
        from botocore.exceptions import ClientError

        try:
            self.client.delete_object(Bucket=self.bucket, Key=stored_filename)
        except ClientError:
            pass

    def get_path(self, stored_filename: str) -> str:
        """Download to a temp file and return local path (for transcription)."""
        import tempfile
        ext = Path(stored_filename).suffix
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
        self.client.download_fileobj(self.bucket, stored_filename, tmp)
        tmp.close()
        return tmp.name


def get_storage():
    if settings.STORAGE_BACKEND == "s3":
        return S3Storage()
    return LocalStorage()
