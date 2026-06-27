"""Cleaning response schemas."""

from pydantic import BaseModel, Field


class CleaningAction(BaseModel):
    """A single cleaning operation applied to the dataset."""

    column: str | None = Field(
        default=None,
        description="Column affected, or None for row-level operations",
    )
    action: str = Field(description="Type of cleaning action performed")
    detail: str = Field(description="Human-readable description of the change")
    affected_count: int = Field(ge=0, description="Number of cells or rows affected")


class CleaningSummary(BaseModel):
    """Summary of all cleaning operations and before/after metrics."""

    original_row_count: int
    cleaned_row_count: int
    duplicates_removed: int
    missing_values_before: int
    missing_values_after: int
    outliers_handled: int
    columns_type_corrected: list[str]
    actions: list[CleaningAction] = Field(default_factory=list)


class CleaningResult(BaseModel):
    """Full output of the data cleaning agent."""

    dataset_id: str
    cleaned_file_path: str
    quality_score: float = Field(ge=0.0, le=100.0, description="Dataset quality score 0–100")
    summary: CleaningSummary
