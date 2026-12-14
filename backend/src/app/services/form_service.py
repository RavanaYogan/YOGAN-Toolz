"""Reading a PDF's fillable form fields, for PDF Form Filler. Library: pypdf.

Each field is reported with a kind the page knows how to draw: text, checkbox,
radio or choice. Push buttons and signature fields are left out, since there is
nothing to type into them.
"""

from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.services.validation_service import ValidationError

MAX_FIELDS = 500

_FLAG_MULTILINE = 1 << 12
_FLAG_RADIO = 1 << 15
_FLAG_PUSHBUTTON = 1 << 16
_OFF = "/Off"


@dataclass(frozen=True)
class FormField:
    name: str
    kind: str
    value: str | bool
    #: Choices for radio and choice fields; a checkbox's one "on" state name.
    options: list[str] = field(default_factory=list)
    multiline: bool = False
    max_length: int | None = None


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value)


def _option_value(option) -> str:
    # /Opt entries are either a string or an [export value, display text] pair.
    if isinstance(option, list) and option:
        return str(option[0])
    return str(option)


def open_form(path: Path) -> PdfReader:
    """Open a PDF for form work, refusing one that needs a password."""
    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValidationError(
                "This PDF is password protected. Unlock it before filling the form."
            )
        return reader
    except (PdfReadError, OSError, ValueError) as exc:
        raise ValidationError("This PDF could not be read.") from exc


def _source_value(raw, key: str):
    """A key pypdf's get_fields leaves out, such as /MaxLen, read from the field itself."""
    source = getattr(raw, "indirect_reference", None)
    return source.get_object().get(key) if source is not None else None


def list_fields(path: Path) -> list[FormField]:
    """Return the fillable fields of a PDF, in document order."""
    reader = open_form(path)
    raw_fields = reader.get_fields() or {}
    fields = []
    for name, raw in raw_fields.items():
        field_type = raw.get("/FT")
        flags = int(raw.get("/Ff", 0) or 0)
        if field_type == "/Tx":
            max_length = raw.get("/MaxLen") or _source_value(raw, "/MaxLen")
            fields.append(
                FormField(
                    name=name,
                    kind="text",
                    value=_text(raw.get("/V")),
                    multiline=bool(flags & _FLAG_MULTILINE),
                    max_length=int(max_length) if max_length else None,
                )
            )
        elif field_type == "/Btn" and not flags & _FLAG_PUSHBUTTON:
            states = [str(state) for state in raw.get("/_States_", []) if str(state) != _OFF]
            current = str(raw.get("/V", _OFF))
            if flags & _FLAG_RADIO:
                fields.append(
                    FormField(
                        name=name,
                        kind="radio",
                        value="" if current == _OFF else current,
                        options=states,
                    )
                )
            else:
                fields.append(
                    FormField(
                        name=name,
                        kind="checkbox",
                        value=current != _OFF,
                        options=states[:1] or ["/Yes"],
                    )
                )
        elif field_type == "/Ch":
            fields.append(
                FormField(
                    name=name,
                    kind="choice",
                    value=_text(raw.get("/V")),
                    options=[_option_value(option) for option in raw.get("/Opt", [])],
                )
            )
        if len(fields) > MAX_FIELDS:
            raise ValidationError(f"Forms with more than {MAX_FIELDS} fields are not supported.")
    return fields
