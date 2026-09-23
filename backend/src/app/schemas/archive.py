from pydantic import BaseModel, Field


class FolderEntry(BaseModel):
    file_id: str
    #: Where the file sits inside the folder, e.g. "photos/2024/a.jpg".
    path: str = Field(min_length=1, max_length=4096)


class FolderToZipRequest(BaseModel):
    entries: list[FolderEntry] = Field(min_length=1)
    output_filename: str = "folder.zip"
