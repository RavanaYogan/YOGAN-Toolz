"""Endpoints for the file and archive tools."""

from pathlib import Path

from fastapi import APIRouter

from app.processors.folder_to_zip import folder_to_zip_processor
from app.schemas.archive import FolderToZipRequest
from app.schemas.common import ProcessResponse
from app.services.tool_service import resolve_inputs, run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/folder-to-zip", response_model=ProcessResponse)
def folder_to_zip(request: FolderToZipRequest) -> ProcessResponse:
    paths = resolve_inputs([entry.file_id for entry in request.entries], kind="any")

    # Always .zip: the suffix is what picks the archive validator.
    stem = Path(request.output_filename).stem or "folder"
    return run_tool(
        folder_to_zip_processor,
        f"{stem}.zip",
        entries=[(path, entry.path) for path, entry in zip(paths, request.entries)],
    )
