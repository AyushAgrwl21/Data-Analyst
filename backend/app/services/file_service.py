"""File upload and storage service."""

import asyncio
import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

import aiofiles
from fastapi import UploadFile

from app.core.config import get_settings
from app.core.exceptions import FileSizeExceededError, FileUploadError
from app.utils.data_utils import read_dataset_shape
from app.utils.file_utils import build_stored_filename, validate_upload_extension

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class SavedFile:
    """Result of persisting an uploaded file to disk."""

    file_id: str
    stored_filename: str
    original_filename: str
    file_path: Path
    file_size: int
    extension: str
    row_count: int
    column_count: int


class FileService:
    """Handles upload validation, storage, and basic dataset inspection."""

    def __init__(self) -> None:
        self._settings = get_settings()

    async def save_upload(self, upload: UploadFile) -> SavedFile:
        """
        Validate, store, and inspect an uploaded dataset file.

        Raises:
            FileUploadError: Missing filename or empty payload.
            UnsupportedFileTypeError: Extension not in allow-list.
            FileSizeExceededError: Payload exceeds configured limit.
            DataProcessingError / DataValidationError: Unreadable or empty file.
        """
        if upload.filename is None or upload.filename.strip() == "":
            raise FileUploadError(
                "Missing filename",
                detail="The upload request must include a filename.",
            )

        original_filename = Path(upload.filename).name
        extension = validate_upload_extension(original_filename)

        content = await upload.read()
        if len(content) == 0:
            raise FileUploadError(
                "Empty file",
                detail="The uploaded file contains no data.",
            )

        max_bytes = self._settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise FileSizeExceededError(
                "File too large",
                detail=(
                    f"Maximum upload size is {self._settings.max_upload_size_mb} MB. "
                    f"Received {len(content) / (1024 * 1024):.2f} MB."
                ),
            )

        file_id = str(uuid.uuid4())
        stored_filename = build_stored_filename(file_id, extension)
        destination = self._settings.upload_dir / stored_filename

        async with aiofiles.open(destination, "wb") as handle:
            await handle.write(content)

        logger.info(
            "Saved upload file_id=%s original=%s stored=%s size=%d",
            file_id,
            original_filename,
            stored_filename,
            len(content),
        )

        row_count, column_count = await asyncio.to_thread(
            read_dataset_shape,
            destination,
            extension,
        )

        return SavedFile(
            file_id=file_id,
            stored_filename=stored_filename,
            original_filename=original_filename,
            file_path=destination,
            file_size=len(content),
            extension=extension,
            row_count=row_count,
            column_count=column_count,
        )
