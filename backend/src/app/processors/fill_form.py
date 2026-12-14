"""PDF Form Filler. Libraries: pypdf fills the fields, pikepdf flattens on request.

Writes the values the user typed into the PDF's own form fields, so the result is
still a normal fillable form, or a flattened one whose answers can no longer be
changed. A checkbox takes true or false; a radio group takes one of its options.
"""

import logging
from pathlib import Path

import pikepdf
from pypdf import PdfWriter

from app.processors.base import Outcome, PDFProcessor
from app.services.form_service import list_fields, open_form
from app.services.validation_service import ValidationError

logger = logging.getLogger(__name__)

_OFF = "/Off"


class FillFormProcessor(PDFProcessor):
    name = "fill_form"

    def _run(
        self,
        output_path: Path,
        *,
        input_path: Path,
        values: dict[str, str | bool],
        flatten: bool = False,
    ) -> Outcome:
        fields = {form_field.name: form_field for form_field in list_fields(input_path)}
        if not fields:
            raise ValidationError("This PDF has no fillable form fields.")

        updates: dict[str, str] = {}
        for name, value in values.items():
            form_field = fields.get(name)
            if form_field is None:
                raise ValidationError(f"The form has no field named '{name}'.")
            if form_field.kind == "checkbox":
                updates[name] = form_field.options[0] if value else _OFF
            elif form_field.kind == "radio":
                if value and value not in form_field.options:
                    raise ValidationError(f"'{value}' is not an option of '{name}'.")
                updates[name] = str(value) if value else _OFF
            else:
                text = str(value)
                if form_field.max_length and len(text) > form_field.max_length:
                    raise ValidationError(
                        f"'{name}' takes at most {form_field.max_length} characters."
                    )
                updates[name] = text

        writer = PdfWriter(clone_from=open_form(input_path))
        for page in writer.pages:
            writer.update_page_form_field_values(page, updates, auto_regenerate=False)
        writer.set_need_appearances_writer(True)
        page_count = len(writer.pages)
        with output_path.open("wb") as sink:
            writer.write(sink)

        if flatten:
            with pikepdf.open(output_path, allow_overwriting_input=True) as pdf:
                pdf.generate_appearance_streams()
                pdf.flatten_annotations(mode="all")
                if "/AcroForm" in pdf.Root:
                    del pdf.Root["/AcroForm"]
                pdf.save(output_path)

        logger.info(
            "Form filled",
            extra={"event": "fill_form.succeeded", "operation": self.name, "fields": len(updates)},
        )
        return Outcome(
            expected_pages=page_count,
            details={"Fields filled": len(updates), "Flattened": "Yes" if flatten else "No"},
        )


fill_form_processor = FillFormProcessor()
