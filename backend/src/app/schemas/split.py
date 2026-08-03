from typing import Literal

from pydantic import BaseModel, Field

from app.processors.split_pdf import MODE_EVERY_N, MODE_EVERY_PAGE, MODE_RANGES


class SplitRequest(BaseModel):
    file_id: str
    mode: Literal[MODE_RANGES, MODE_EVERY_PAGE, MODE_EVERY_N] = MODE_RANGES
    #: Required for "ranges", e.g. "1-5, 8, 10-15".
    pages: str | None = None
    #: Required for "every_n".
    every_n: int | None = Field(default=None, ge=1)
