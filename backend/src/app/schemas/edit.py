from typing import Literal

from pydantic import BaseModel


class RotateRequest(BaseModel):
    file_id: str
    #: Degrees clockwise. 270 is the same as 90 counter-clockwise.
    rotation: Literal[90, 180, 270]
    #: Page range, e.g. "1-5, 8". None rotates every page.
    pages: str | None = None
