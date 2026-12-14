from pydantic import BaseModel, Field

from app.processors.protect_pdf import MIN_PASSWORD_LENGTH


class ProtectRequest(BaseModel):
    file_id: str
    #: Never logged, never echoed back, never stored.
    password: str = Field(min_length=MIN_PASSWORD_LENGTH)


class UnlockRequest(BaseModel):
    file_id: str
    #: Never logged, never echoed back, never stored.
    password: str = ""


class FlattenRequest(BaseModel):
    file_id: str
