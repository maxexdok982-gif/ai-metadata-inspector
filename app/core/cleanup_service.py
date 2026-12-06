from pathlib import Path

from app.core.cleaner import (
    SUPPORTED_FORMATS,
    clean_office_copy,
    preview_cleanup,
)
from app.core.pdf_cleaner import (
    clean_pdf_copy,
    preview_pdf_cleanup,
)
from app.core.scanner import scan_file


def preview_file(source):

    extension = Path(source).suffix.lower()

    if extension in SUPPORTED_FORMATS:
        return preview_cleanup(source)

    if extension == ".pdf":
        return preview_pdf_cleanup(source)

    raise ValueError("Cleanup supports Office and PDF only")


def clean_file(source, destination, selected_fields):

    extension = Path(source).suffix.lower()

    if extension in SUPPORTED_FORMATS:
        report = clean_office_copy(source, destination, selected_fields)

    elif extension == ".pdf":
        report = clean_pdf_copy(source, destination, selected_fields)

    else:
        raise ValueError("Cleanup supports Office and PDF only")

    verification = scan_file(destination)

    report["verification"] = {
        "scan_completed": verification.scan_completed,
        "integrity_verified": verification.integrity_verified,
        "errors": verification.errors,
    }

    return report
