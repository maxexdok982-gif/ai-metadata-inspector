from pathlib import Path

from pypdf import PdfReader, PdfWriter

from app.core.cleaner import is_protected_value
from app.core.integrity import calculate_sha256
from app.parsers.provenance import inspect_provenance_bytes

MAX_PDF_SIZE = 64 * 1024 * 1024

PERSONAL_FIELDS = {
    "/Author",
}


def validate_pdf(reader, raw):

    if reader.is_encrypted:
        raise ValueError("Encrypted PDF")

    root = reader.trailer["/Root"].get_object()

    if "/AcroForm" in root or "/Perms" in root:
        raise ValueError("PDF forms or signatures are not supported")

    if "/Metadata" in root:
        raise ValueError("PDF with XMP requires extended validation")

    if b"/ByteRange" in raw:
        raise ValueError("Possible digital signature detected")

    provenance = inspect_provenance_bytes(raw)

    if provenance.get("candidate_detected"):
        raise ValueError("Protected provenance detected")


def read_pdf(source):

    source = Path(source)

    if source.suffix.lower() != ".pdf":
        raise ValueError("Expected PDF file")

    if source.stat().st_size > MAX_PDF_SIZE:
        raise ValueError("PDF size limit exceeded")

    raw = source.read_bytes()

    from io import BytesIO

    reader = PdfReader(BytesIO(raw), strict=False)

    validate_pdf(reader, raw)

    return reader


def preview_pdf_cleanup(source):

    reader = read_pdf(source)

    metadata = reader.metadata or {}

    changes = []

    for field in PERSONAL_FIELDS:
        value = str(metadata.get(field, ""))

        if value.strip() and not is_protected_value(value):
            changes.append(
                {
                    "field": field,
                    "value": value,
                    "source": "PDF document information",
                    "action": "remove",
                }
            )

    return changes


def clean_pdf_copy(source, destination, selected_fields):

    source = Path(source)
    destination = Path(destination)

    if source.resolve() == destination.resolve():
        raise ValueError("Original cannot be overwritten")

    if destination.exists():
        raise FileExistsError(destination)

    if destination.suffix.lower() != ".pdf":
        raise ValueError("Expected PDF destination")

    original_hash = calculate_sha256(source)

    reader = read_pdf(source)

    metadata = dict(reader.metadata or {})

    removed = []

    for field in set(selected_fields) & PERSONAL_FIELDS:
        value = str(metadata.get(field, ""))

        if value.strip() and not is_protected_value(value):
            del metadata[field]

            removed.append(field)

    if not removed:
        raise ValueError("No eligible fields selected")

    writer = PdfWriter(clone_from=reader)

    writer.metadata = metadata

    created = False

    try:
        with destination.open("xb") as output:
            created = True

            writer.write(output)

        if calculate_sha256(source) != original_hash:
            raise RuntimeError("Original changed during processing")

        verification = PdfReader(destination)

        if len(verification.pages) != len(reader.pages):
            raise RuntimeError("PDF page count changed")

        return {
            "original": str(source),
            "output": str(destination),
            "removed_fields": removed,
            "original_sha256": original_hash,
            "output_sha256": calculate_sha256(destination),
            "original_preserved": True,
        }

    except Exception:
        if created:
            destination.unlink(missing_ok=True)

        raise
