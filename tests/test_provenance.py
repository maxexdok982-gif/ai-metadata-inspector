import struct
import zlib
from io import BytesIO
from zipfile import ZipFile

from PIL import Image
from pypdf import PdfWriter

from app.analyzers.provenance import (
    analyze_provenance,
)
from app.core.integrity import calculate_sha256
from app.core.models import (
    FileMetadata,
    FileType,
)
from app.core.scanner import scan_file
from app.parsers.provenance import (
    C2PA_UUID,
    inspect_jpeg_segments,
    inspect_png_chunks,
    inspect_provenance,
    inspect_provenance_bytes,
)


def make_png_chunk(chunk_type, data):

    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF

    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def make_c2pa_png():

    buffer = BytesIO()

    Image.new("RGB", (20, 20)).save(buffer, format="PNG")

    data = buffer.getvalue()

    chunk = make_png_chunk(b"caBX", b"test" + C2PA_UUID)

    # Вставляем перед IEND
    return data[:-12] + chunk + data[-12:]


def test_clean_binary():

    result = inspect_provenance_bytes(b"normal file")

    assert not result["candidate_detected"]


def test_c2pa_uuid():

    result = inspect_provenance_bytes(b"test" + C2PA_UUID)

    assert result["candidate_detected"]


def test_c2pa_claim():

    result = inspect_provenance_bytes(b"c2pa.claim")

    assert result["candidate_detected"]


def test_content_credentials():

    result = inspect_provenance_bytes(b"Content Credentials")

    assert result["candidate_detected"]


def test_not_verified():

    result = inspect_provenance_bytes(C2PA_UUID)

    assert not result["cryptographically_verified"]


def test_png_container():

    findings = inspect_png_chunks(make_c2pa_png())

    assert len(findings) == 1

    assert findings[0]["type"] == "PNG caBX"


def test_invalid_png():

    assert inspect_png_chunks(b"not png") == []


def test_jpeg_container():

    payload = b"JP" + b"\x00" * 6 + b"jumb" + C2PA_UUID

    length = struct.pack(">H", len(payload) + 2)

    data = b"\xff\xd8" + b"\xff\xeb" + length + payload + b"\xff\xd9"

    findings = inspect_jpeg_segments(data)

    assert len(findings) == 1


def test_invalid_jpeg():

    assert inspect_jpeg_segments(b"not jpeg") == []


def test_read_only(tmp_path):

    path = tmp_path / "image.png"

    path.write_bytes(make_c2pa_png())

    before = calculate_sha256(path)

    inspect_provenance(path)

    assert calculate_sha256(path) == before


def test_provenance_analyzer():

    metadata = FileMetadata(
        filename="sample.png",
        extension=".png",
        size_bytes=100,
        file_type=FileType.IMAGE,
    )

    metadata.properties["provenance"] = inspect_provenance_bytes(make_c2pa_png())

    findings = analyze_provenance(metadata)

    assert any(item.rule_id == "PR008" for item in findings)


def test_image_integration(tmp_path):

    path = tmp_path / "sample.png"

    path.write_bytes(make_c2pa_png())

    result = scan_file(path)

    assert result.integrity_verified

    assert any(item.rule_id == "PR008" for item in result.findings)


def test_office_embedded_provenance(tmp_path):

    path = tmp_path / "sample.xlsx"

    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")

        archive.writestr("xl/workbook.xml", "<workbook/>")

        archive.writestr("xl/media/image1.png", make_c2pa_png())

    result = scan_file(path)

    assert result.integrity_verified

    assert any(item.rule_id == "PR008" for item in result.findings)


def test_pdf_structure(tmp_path):

    path = tmp_path / "sample.pdf"

    writer = PdfWriter()

    writer.add_blank_page(width=595, height=842)

    with path.open("wb") as file:
        writer.write(file)

    result = scan_file(path)

    assert "pdf_structure" in (result.metadata.properties)

    assert result.integrity_verified
