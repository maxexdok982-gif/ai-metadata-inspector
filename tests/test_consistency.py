from app.analyzers.consistency import (
    analyze_consistency,
)
from app.core.models import FileMetadata, FileType


def make_metadata():

    return FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=100,
        file_type=FileType.OFFICE,
        properties={"office_format": "Excel"},
    )


def has_rule(metadata, rule_id):

    return any(item.rule_id == rule_id for item in analyze_consistency(metadata))


def test_clean_metadata():

    assert analyze_consistency(make_metadata()) == []


def test_wrong_extension():

    metadata = make_metadata()

    metadata.extension = ".docx"

    assert has_rule(metadata, "CS001")


def test_missing_part():

    metadata = make_metadata()

    metadata.properties["content_types"] = [{"PartName": "/xl/workbook.xml"}]

    assert has_rule(metadata, "CS002")


def test_existing_part():

    metadata = make_metadata()

    metadata.properties["content_types"] = [{"PartName": "/xl/workbook.xml"}]

    metadata.internal_files = [{"name": "xl/workbook.xml"}]

    assert not has_rule(metadata, "CS002")


def test_macro_mismatch():

    metadata = make_metadata()

    metadata.properties["has_macros"] = True

    assert has_rule(metadata, "CS003")


def test_valid_macro_format():

    metadata = make_metadata()

    metadata.extension = ".xlsm"

    metadata.properties["has_macros"] = True

    assert not has_rule(metadata, "CS003")


def test_local_path():

    metadata = make_metadata()

    metadata.properties["xml_inspection"] = {
        "stored_paths": [
            {
                "source": "xl/workbook.xml",
                "value": r"C:\Users\Test\Desktop",
            }
        ]
    }

    assert has_rule(metadata, "CS004")


def test_xml_error():

    metadata = make_metadata()

    metadata.properties["xml_inspection"] = {
        "errors": [{"source": "broken.xml", "error": "Invalid XML"}]
    }

    assert has_rule(metadata, "CS005")


def test_external_link():

    metadata = make_metadata()

    metadata.properties["xml_inspection"] = {
        "external_relationships": [
            {"source": "sample.rels", "target": "https://example.com"}
        ]
    }

    assert has_rule(metadata, "CS006")


def test_xml_declaration_mismatch():

    metadata = make_metadata()

    metadata.properties["xml_inspection"] = {
        "xml_profiles": [
            {
                "source": "xl/worksheets/sheet1.xml",
                "root": "worksheet",
                "has_xml_declaration": True,
            },
            {
                "source": "xl/worksheets/sheet2.xml",
                "root": "worksheet",
                "has_xml_declaration": False,
            },
        ]
    }

    assert has_rule(metadata, "CS007")


def test_pdf_extension():

    metadata = make_metadata()

    metadata.file_type = FileType.PDF

    assert has_rule(metadata, "CS008")


def test_image_extension():

    metadata = make_metadata()

    metadata.file_type = FileType.IMAGE

    metadata.extension = ".jpg"

    metadata.properties = {"image": {"format": "PNG"}}

    assert has_rule(metadata, "CS009")
