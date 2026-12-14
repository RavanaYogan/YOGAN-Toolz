from pydantic import BaseModel


class ShareRequest(BaseModel):
    file_id: str


class ShareResponse(BaseModel):
    share_id: str
    filename: str
    #: Epoch second the link stops working.
    expires_at: int
    #: Path of the public link on this API, e.g. /api/v1/shares/<id>.
    path: str


class RevokeResponse(BaseModel):
    revoked: bool
