from pydantic import BaseModel, Field


class PageSelectionRequest(BaseModel):
    """Shared by Remove pages and Extract pages."""

    file_id: str
    #: Page range syntax, e.g. "1-5, 8, 10-15".
    pages: str = Field(min_length=1)


class OrganizeRequest(BaseModel):
    file_id: str
    #: 1-based page numbers in the order they should appear. Omitted pages are dropped.
    order: list[int] = Field(min_length=1)
