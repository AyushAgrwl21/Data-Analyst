"""Dataset request/response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class UploadResponse(BaseModel):
    """Response returned after a successful file upload."""

    file_id: str = Field(description="Unique identifier for the uploaded file")
    filename: str = Field(description="Original filename provided by the client")
    row_count: int = Field(description="Number of data rows detected")
    column_count: int = Field(description="Number of columns detected")


class DatasetResponse(BaseModel):
    """Full dataset metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    original_filename: str
    file_size: int
    row_count: int | None
    column_count: int | None
    status: str
    created_at: str
    updated_at: str
