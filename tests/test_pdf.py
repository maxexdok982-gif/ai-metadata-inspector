from pypdf import PdfWriter

from app.core.integrity import calculate_sha256
from app.core.models import FileType
from app.parsers.pdf import parse_pdf


def create_sample_pdf(tmp_path):

    path = tmp_path / "sample.pdf"

    writer = PdfWriter()

    writer.add_blank_page(width=595, height=842)

    writer.add_metadata(
        {
            "/Author": "Test Author",
            "/Creator": "Test Creator",
            "/Producer": "Test Producer",
            "/Title": "Test Document",
            "/CreationDate": "D:20261101120000Z",
        }
    )

    with path.open("wb") as file:
        writer.write(file)

    return path


def test_pdf_type(tmp_path):

    path = create_sample_pdf(tmp_path)

    result = parse_pdf(path)

    assert result.file_type == FileType.PDF


def test_pdf_author(tmp_path):

    path = create_sample_pdf(tmp_path)

    result = parse_pdf(path)

    assert result.properties["document"]["Author"] == "Test Author"


def test_pdf_producer(tmp_path):

    path = create_sample_pdf(tmp_path)

    result = parse_pdf(path)

    assert result.properties["document"]["Producer"] == "Test Producer"


def test_pdf_page_count(tmp_path):

    path = create_sample_pdf(tmp_path)

    result = parse_pdf(path)

    assert result.properties["pdf"]["page_count"] == 1


def test_pdf_creation_date(tmp_path):

    path = create_sample_pdf(tmp_path)

    result = parse_pdf(path)

    assert result.created_at == ("D:20261101120000Z")


def test_pdf_integrity(tmp_path):

    path = create_sample_pdf(tmp_path)

    before = calculate_sha256(path)

    parse_pdf(path)

    assert before == calculate_sha256(path)


def test_encrypted_pdf(tmp_path):

    path = tmp_path / "encrypted.pdf"

    writer = PdfWriter()

    writer.add_blank_page(width=595, height=842)

    writer.encrypt("secret-password")

    with path.open("wb") as file:
        writer.write(file)

    result = parse_pdf(path)

    assert result.properties["pdf"]["encrypted"] is True

    assert result.properties["pdf"]["analysis_limited"] is True
