"""File validation and path utilities."""

import re
from pathlib import Path

from app.core.config import get_settings
from app.core.exceptions import FileUploadError, UnsupportedFileTypeError

ALLOWED_UPLOAD_EXTENSIONS = frozenset({"csv", "xlsx"})

_EXTENSION_PATTERN = re.compile(r"^\.([a-zA-Z0-9]+)$")


def get_file_extension(filename: str) -> str:
    """Return the lowercase file extension without the leading dot."""
    suffix = Path(filename).suffix.lower()
    match = _EXTENSION_PATTERN.match(suffix)
    if match is None:
        return ""
    return match.group(1)


def validate_upload_extension(filename: str) -> str:
    """
    Validate that the filename has an allowed extension.

    Returns:
        The normalized extension (e.g. ``csv``).

    Raises:
        UnsupportedFileTypeError: If the extension is not csv or xlsx.
        FileUploadError: If the filename has no extension.
    """
    extension = get_file_extension(filename)
    if extension == "":
        raise FileUploadError(
            "Invalid filename",
            detail="The uploaded file must include a valid extension.",
        )

    settings = get_settings()
    allowed = {ext.lower() for ext in settings.allowed_extensions}
    if extension not in allowed:
        raise UnsupportedFileTypeError(
            "Unsupported file type",
            detail=(
                f"Only {', '.join(sorted(allowed)).upper()} files are accepted. "
                f"Received: .{extension}"
            ),
        )

    return extension


def build_stored_filename(file_id: str, extension: str) -> str:
    """Build a safe on-disk filename using the file ID and extension."""
    safe_extension = extension.lower()
    return f"{file_id}.{safe_extension}"
