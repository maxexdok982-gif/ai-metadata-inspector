from app.analyzers.origin import analyze_origin
from app.core.models import FileMetadata, FileType, ScanResult


def make_result(properties=None):
    metadata = FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=1024,
        file_type=FileType.OFFICE,
        properties=properties or {},
    )

    return ScanResult(metadata=metadata)


def test_empty_origin():
    result = analyze_origin(make_result())

    assert result["declared_application"] is None
    assert result["unique_ai_markers"] == 0
    assert result["unique_software_markers"] == 0


def test_office_application():
    result = analyze_origin(
        make_result(
            {
                "application": {
                    "Application": "Microsoft Excel",
                    "AppVersion": "16.0",
                }
            }
        )
    )

    assert result["declared_application"] == "Microsoft Excel"
    assert result["application_version"] == "16.0"


def test_document_creator():
    result = analyze_origin(
        make_result(
            {
                "core": {
                    "creator": "Test Author",
                    "lastModifiedBy": "Test Editor",
                }
            }
        )
    )

    assert result["creator"] == "Test Author"
    assert result["last_modified_by"] == "Test Editor"


def test_pdf_producer():
    result = analyze_origin(
        make_result({"document": {"Producer": "Test PDF Producer"}})
    )

    assert result["declared_application"] == "Test PDF Producer"


def test_origin_limitations():
    result = analyze_origin(make_result())

    assert len(result["limitations"]) >= 3
