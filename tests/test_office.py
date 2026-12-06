from io import BytesIO
from zipfile import ZipFile

import pytest
from PIL import Image

from app.core.integrity import calculate_sha256
from app.core.models import FileType
from app.parsers.office import parse_office

CORE_XML = """
<cp:coreProperties
 xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/"
 xmlns:dcterms="http://purl.org/dc/terms/">

    <dc:creator>Test Author</dc:creator>
    <dc:title>Test Invoice</dc:title>

    <cp:lastModifiedBy>
        Test Editor
    </cp:lastModifiedBy>

    <dcterms:created>
        2026-11-01T10:00:00Z
    </dcterms:created>

    <dcterms:modified>
        2026-11-30T12:00:00Z
    </dcterms:modified>

</cp:coreProperties>
"""


APP_XML = """
<Properties
 xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">

    <Application>Microsoft Excel</Application>
    <AppVersion>16.0300</AppVersion>

</Properties>
"""


WORKBOOK_XML = """
<workbook
 xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">

    <sheets>
        <sheet name="Invoice" sheetId="1"/>
        <sheet name="Private" sheetId="2" state="hidden"/>
        <sheet name="System" sheetId="3" state="veryHidden"/>
    </sheets>

</workbook>
"""


CUSTOM_XML = """
<Properties>
    <property name="Generator">
        <value>Test Generator</value>
    </property>
</Properties>
"""


@pytest.fixture
def sample_xlsx(tmp_path):

    path = tmp_path / "invoice.xlsx"

    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")

        archive.writestr("docProps/core.xml", CORE_XML)

        archive.writestr("docProps/app.xml", APP_XML)

        archive.writestr("docProps/custom.xml", CUSTOM_XML)

        archive.writestr("xl/workbook.xml", WORKBOOK_XML)

        archive.writestr("xl/worksheets/sheet1.xml", "<worksheet/>")

    return path


def test_parse_xlsx(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.file_type == FileType.OFFICE

    assert result.properties["office_format"] == ("Excel")


def test_author(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["core"]["creator"] == ("Test Author")


def test_editor(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["core"]["lastModifiedBy"] == "Test Editor"


def test_application(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["application"]["Application"] == "Microsoft Excel"


def test_document_dates(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.created_at == ("2026-11-01T10:00:00Z")

    assert result.modified_at == ("2026-11-30T12:00:00Z")


def test_custom_properties(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["custom"]["Generator"] == "Test Generator"


def test_sheet_count(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["excel"]["sheet_count"] == 3


def test_hidden_sheets(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert result.properties["excel"]["hidden_sheets"] == ["Private", "System"]


def test_archive_metadata(sample_xlsx):

    result = parse_office(sample_xlsx)

    assert len(result.internal_files) == 6

    assert all("crc32" in item for item in result.internal_files)


def test_macros(sample_xlsx):

    with ZipFile(sample_xlsx, "a") as archive:
        archive.writestr("xl/vbaProject.bin", b"test")

    result = parse_office(sample_xlsx)

    assert result.properties["has_macros"] is True


def test_embedded_image(sample_xlsx):

    buffer = BytesIO()

    Image.new("RGB", (10, 10)).save(buffer, format="PNG")

    with ZipFile(sample_xlsx, "a") as archive:
        archive.writestr("xl/media/image1.png", buffer.getvalue())

    result = parse_office(sample_xlsx)

    assert len(result.embedded_images) == 1

    assert result.embedded_images[0]["width"] == 10


def test_original_unchanged(sample_xlsx):

    before = calculate_sha256(sample_xlsx)

    parse_office(sample_xlsx)

    after = calculate_sha256(sample_xlsx)

    assert before == after


@pytest.mark.parametrize(
    "extension, internal_path, family",
    [
        ("docx", "word/document.xml", "Word"),
        ("docm", "word/document.xml", "Word"),
        ("pptx", "ppt/presentation.xml", "PowerPoint"),
        ("pptm", "ppt/presentation.xml", "PowerPoint"),
        ("xlsx", "xl/workbook.xml", "Excel"),
        ("xlsm", "xl/workbook.xml", "Excel"),
        ("xltx", "xl/workbook.xml", "Excel"),
        ("xltm", "xl/workbook.xml", "Excel"),
    ],
)
def test_office_formats(tmp_path, extension, internal_path, family):

    path = tmp_path / f"test.{extension}"

    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")

        archive.writestr(internal_path, "<root/>")

    result = parse_office(path)

    assert result.properties["office_format"] == family
