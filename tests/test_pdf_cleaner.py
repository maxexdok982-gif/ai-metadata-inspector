import pytest
from pypdf import PdfReader, PdfWriter

from app.core.integrity import calculate_sha256
from app.core.pdf_cleaner import (
    clean_pdf_copy,
    preview_pdf_cleanup,
)


@pytest.fixture
def sample_pdf(tmp_path):
    path = tmp_path / "sample.pdf"

    writer = PdfWriter()

    writer.add_blank_page(width=595, height=842)

    writer.add_metadata(
        {
            "/Author": "Test Author",
            "/Title": "Test Document",
            "/Producer": "Test Producer",
        }
    )

    with path.open("wb") as output:
        writer.write(output)

    return path


def test_preview_preserves_original(sample_pdf):
    before = calculate_sha256(sample_pdf)

    changes = preview_pdf_cleanup(sample_pdf)

    assert isinstance(changes, list)
    assert calculate_sha256(sample_pdf) == before


def test_original_overwrite_rejected(sample_pdf):
    with pytest.raises(ValueError):
        clean_pdf_copy(
            sample_pdf,
            sample_pdf,
            ["/Author"],
        )


def test_existing_destination_rejected(sample_pdf, tmp_path):
    destination = tmp_path / "existing.pdf"
    destination.write_bytes(b"Existing file")

    with pytest.raises(FileExistsError):
        clean_pdf_copy(
            sample_pdf,
            destination,
            ["/Author"],
        )

    assert destination.read_bytes() == b"Existing file"


def test_invalid_destination_extension(sample_pdf, tmp_path):
    with pytest.raises(ValueError):
        clean_pdf_copy(
            sample_pdf,
            tmp_path / "output.txt",
            ["/Author"],
        )


def test_empty_selection(sample_pdf, tmp_path):
    destination = tmp_path / "output.pdf"

    with pytest.raises(ValueError):
        clean_pdf_copy(sample_pdf, destination, [])

    assert not destination.exists()


def test_encrypted_pdf_rejected(tmp_path):
    path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.encrypt("test-password")

    with path.open("wb") as output:
        writer.write(output)

    with pytest.raises(ValueError, match="Encrypted"):
        preview_pdf_cleanup(path)


def test_possible_signature_rejected(sample_pdf):
    with sample_pdf.open("ab") as output:
        output.write(b"\n% /ByteRange\n")

    with pytest.raises(ValueError, match="signature"):
        preview_pdf_cleanup(sample_pdf)


def test_invalid_source_extension(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("Test", encoding="utf-8")

    with pytest.raises(ValueError):
        preview_pdf_cleanup(path)


def test_cleanup_preserves_document(sample_pdf, tmp_path):
    destination = tmp_path / "cleaned.pdf"
    original_hash = calculate_sha256(sample_pdf)

    report = clean_pdf_copy(
        sample_pdf,
        destination,
        ["/Author"],
    )

    original = PdfReader(sample_pdf)
    cleaned = PdfReader(destination)

    assert destination.exists()
    assert report["original_preserved"] is True
    assert calculate_sha256(sample_pdf) == original_hash
    assert len(original.pages) == len(cleaned.pages)
    assert "/Author" not in cleaned.metadata
    assert cleaned.metadata["/Title"] == original.metadata["/Title"]
    assert cleaned.metadata["/Producer"] == original.metadata["/Producer"]


def test_provenance_marker_rejected(sample_pdf):
    with sample_pdf.open("ab") as output:
        output.write(b"\n% c2pa.claim\n")

    with pytest.raises(ValueError, match="Protected provenance"):
        preview_pdf_cleanup(sample_pdf)


def test_preview_contains_author(sample_pdf):
    changes = preview_pdf_cleanup(sample_pdf)

    assert any(
        change["field"] == "/Author" and change["value"] == "Test Author"
        for change in changes
    )
