from zipfile import ZipFile

import pytest

from app.core.file_detector import detect_file_type
from app.core.models import FileType


def test_detect_pdf(tmp_path):
    file = tmp_path / "sample.pdf"
    file.write_bytes(b"%PDF-1.7")
    assert detect_file_type(file) == FileType.PDF


def test_detect_png(tmp_path):
    file = tmp_path / "sample.png"
    file.write_bytes(b"\x89PNG\r\n\x1a\n")
    assert detect_file_type(file) == FileType.IMAGE


def test_detect_unknown(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("Unknown format")
    assert detect_file_type(file) == FileType.UNKNOWN


@pytest.mark.parametrize(
    "extension, internal_path",
    [
        ("xlsx", "xl/workbook.xml"),
        ("docx", "word/document.xml"),
        ("pptx", "ppt/presentation.xml"),
    ],
)
def test_detect_office(tmp_path, extension, internal_path):
    file = tmp_path / f"sample.{extension}"

    with ZipFile(file, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(internal_path, "<root/>")

    assert detect_file_type(file) == FileType.OFFICE


def test_fake_xlsx(tmp_path):
    file = tmp_path / "fake.xlsx"

    with ZipFile(file, "w") as archive:
        archive.writestr("sample.txt", "Not Excel")

    assert detect_file_type(file) == FileType.UNKNOWN


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        detect_file_type(tmp_path / "missing.xlsx")
