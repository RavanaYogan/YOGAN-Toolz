from pydantic import BaseModel, Field

from app.processors.merge_pdf import MAX_FILES, MIN_FILES


class MergeRequest(BaseModel):
    """File order in `file_ids` is the merge order."""

    file_ids: list[str] = Field(min_length=MIN_FILES, max_length=MAX_FILES)
    output_filename: str = "merged.pdf"
