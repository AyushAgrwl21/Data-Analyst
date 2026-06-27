"""
Domain-specific exception hierarchy.

Using a typed exception tree lets route handlers catch at the right granularity
and return the correct HTTP status without leaking internal details.
"""


class DataAnalystError(Exception):
    """Root exception — catch this to handle all app-level errors."""

    def __init__(self, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail or message


# ── File / Upload ────────────────────────────────────────────────────────────

class FileUploadError(DataAnalystError):
    """Raised when a file cannot be saved or is rejected during upload."""


class UnsupportedFileTypeError(FileUploadError):
    """Raised when the uploaded file extension is not in the allow-list."""


class FileSizeExceededError(FileUploadError):
    """Raised when the uploaded file exceeds the configured size limit."""


# ── Dataset / Processing ──────────────────────────────────────────────────────

class DatasetNotFoundError(DataAnalystError):
    """Raised when a requested dataset ID does not exist in the database."""


class DataProcessingError(DataAnalystError):
    """Raised when Pandas / NumPy operations fail during analysis or cleaning."""


class DataValidationError(DataAnalystError):
    """Raised when the dataset does not meet minimum quality requirements."""


# ── Agent ─────────────────────────────────────────────────────────────────────

class AgentError(DataAnalystError):
    """Raised when a LangGraph agent encounters an unrecoverable error."""


class AgentTimeoutError(AgentError):
    """Raised when an agent run exceeds the configured timeout."""


# ── AI / LLM ──────────────────────────────────────────────────────────────────

class LLMError(DataAnalystError):
    """Raised when the Gemini API call fails."""


class LLMRateLimitError(LLMError):
    """Raised on 429 responses from the Gemini API."""


# ── Report ────────────────────────────────────────────────────────────────────

class ReportGenerationError(DataAnalystError):
    """Raised when PDF / report rendering fails."""
