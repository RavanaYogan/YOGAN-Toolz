"""Endpoints for Sign PDF, PDF Form Filler and Redact PDF."""

from dataclasses import asdict

from fastapi import APIRouter

from app.processors.fill_form import fill_form_processor
from app.processors.redact_pdf import Box, redact_pdf_processor
from app.processors.sign_pdf import Placement, sign_pdf_processor
from app.schemas.common import ProcessResponse
from app.schemas.forms import (
    FillFormRequest,
    FormFieldModel,
    FormFieldsRequest,
    FormFieldsResponse,
    RedactRequest,
    SignRequest,
)
from app.services.form_service import list_fields
from app.services.tool_service import resolve_inputs, run_tool

router = APIRouter(prefix="/tools", tags=["tools"])


@router.post("/sign-pdf", response_model=ProcessResponse)
def sign_pdf(request: SignRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id])
    (signature_path,) = resolve_inputs([request.signature_id], kind="image")
    return run_tool(
        sign_pdf_processor,
        f"{input_path.stem}_signed.pdf",
        input_path=input_path,
        signature_path=signature_path,
        placements=[Placement(**placement.model_dump()) for placement in request.placements],
    )


@router.post("/form-fields", response_model=FormFieldsResponse)
def form_fields(request: FormFieldsRequest) -> FormFieldsResponse:
    (input_path,) = resolve_inputs([request.file_id])
    return FormFieldsResponse(
        fields=[FormFieldModel(**asdict(form_field)) for form_field in list_fields(input_path)]
    )


@router.post("/fill-form", response_model=ProcessResponse)
def fill_form(request: FillFormRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id])
    return run_tool(
        fill_form_processor,
        f"{input_path.stem}_filled.pdf",
        input_path=input_path,
        values=request.values,
        flatten=request.flatten,
    )


@router.post("/redact", response_model=ProcessResponse)
def redact_pdf(request: RedactRequest) -> ProcessResponse:
    (input_path,) = resolve_inputs([request.file_id])
    return run_tool(
        redact_pdf_processor,
        f"{input_path.stem}_redacted.pdf",
        input_path=input_path,
        boxes=[Box(**box.model_dump()) for box in request.boxes],
        terms=request.terms,
        match_case=request.match_case,
    )
