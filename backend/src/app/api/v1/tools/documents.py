"""Endpoints for the Convert to PDF tools that start from text, web pages, e-books and archives."""

from fastapi import APIRouter

from app.processors.csv_to_pdf import csv_to_pdf_processor
from app.processors.epub_to_pdf import epub_to_pdf_processor
from app.processors.html_to_pdf import html_to_pdf_processor
from app.processors.txt_to_pdf import txt_to_pdf_processor
from app.processors.zip_to_pdf import zip_to_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.documents import (
    CSVToPDFRequest,
    EpubToPDFRequest,
    HTMLToPDFRequest,
    TXTToPDFRequest,
    ZipToPDFRequest,
)
from app.services.tool_service import resolve_inputs, run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/txt-to-pdf", response_model=ProcessResponse)
def txt_to_pdf(request: TXTToPDFRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id], kind="text")
    return run_tool(
        txt_to_pdf_processor,
        f"{input_path.stem}.pdf",
        input_path=input_path,
        page_size=request.page_size,
        font=request.font,
        font_size=request.font_size,
    )


@router.post("/csv-to-pdf", response_model=ProcessResponse)
def csv_to_pdf(request: CSVToPDFRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id], kind="text")
    return run_tool(
        csv_to_pdf_processor,
        f"{input_path.stem}.pdf",
        input_path=input_path,
        page_size=request.page_size,
        orientation=request.orientation,
        header=request.header,
    )


@router.post("/zip-to-pdf", response_model=ProcessResponse)
def zip_to_pdf(request: ZipToPDFRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id], kind="zip")
    return run_tool(zip_to_pdf_processor, f"{input_path.stem}.pdf", input_path=input_path)


@router.post("/html-to-pdf", response_model=ProcessResponse)
def html_to_pdf(request: HTMLToPDFRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id], kind="text")
    return run_tool(
        html_to_pdf_processor,
        f"{input_path.stem}.pdf",
        input_path=input_path,
        page_size=request.page_size,
    )


@router.post("/epub-to-pdf", response_model=ProcessResponse)
def epub_to_pdf(request: EpubToPDFRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id], kind="zip")
    return run_tool(
        epub_to_pdf_processor,
        f"{input_path.stem}.pdf",
        input_path=input_path,
        page_size=request.page_size,
    )
