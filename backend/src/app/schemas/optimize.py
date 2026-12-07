from typing import Literal

from pydantic import BaseModel

class CompressRequest(BaseModel):
    file_id: str
    level: Literal["low", "balanced", "maximum"] = "balanced"


class RepairRequest(BaseModel):
    file_id: str
