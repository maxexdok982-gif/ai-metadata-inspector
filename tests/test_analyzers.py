from app.analyzers.ai_markers import (
    analyze_ai_markers,
)
from app.analyzers.software import (
    analyze_software,
)
from app.analyzers.structure import (
    analyze_structure,
)
from app.analyzers.timestamps import (
    analyze_timestamps,
    parse_timestamp,
)
from app.core.models import (
    FileMetadata,
    FileType,
    FindingCategory,
)


def make_metadata():
    return FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=100,
        file_type=FileType.OFFICE,
    )


def test_ai_marker():

    metadata = make_metadata()

    metadata.properties = {"creator": "ChatGPT"}

    findings = analyze_ai_markers(metadata)

    assert len(findings) == 1
    assert findings[0].rule_id == "AI001"


def test_no_ai_marker():

    metadata = make_metadata()

    metadata.properties = {"application": "Microsoft Excel"}

    assert analyze_ai_markers(metadata) == []


def test_case_insensitive():

    metadata = make_metadata()

    metadata.properties = {"creator": "CHATGPT"}

    assert len(analyze_ai_markers(metadata)) == 1


def test_embedded_ai_marker():

    metadata = make_metadata()

    metadata.embedded_images = [
        {"source": "xl/media/image1.png", "metadata": {"Software": "Midjourney"}}
    ]

    findings = analyze_ai_markers(metadata)

    assert len(findings) == 1
    assert findings[0].rule_id == "AI007"


def test_software_marker():

    metadata = make_metadata()

    metadata.properties = {"application": "openpyxl"}

    findings = analyze_software(metadata)

    assert len(findings) == 1

    assert findings[0].category == (FindingCategory.SOFTWARE)


def test_software_not_ai():

    metadata = make_metadata()

    metadata.properties = {"application": "openpyxl"}

    assert analyze_ai_markers(metadata) == []


def test_marker_word_boundary():

    metadata = make_metadata()

    metadata.properties = {"creator": "notchatgpt"}

    assert analyze_ai_markers(metadata) == []


def test_timestamp_order():

    metadata = make_metadata()

    metadata.created_at = "2026-11-30T12:00:00Z"

    metadata.modified_at = "2026-11-01T12:00:00Z"

    findings = analyze_timestamps(metadata)

    assert any(item.rule_id == "TS001" for item in findings)


def test_valid_timestamp_order():

    metadata = make_metadata()

    metadata.created_at = "2025-01-01T12:00:00Z"

    metadata.modified_at = "2025-02-01T12:00:00Z"

    assert analyze_timestamps(metadata) == []


def test_zip_timestamp_anomaly():

    metadata = make_metadata()

    metadata.internal_files = [
        {"name": f"file{i}.xml", "modified": "1980-01-01T00:00:00"} for i in range(10)
    ]

    metadata.internal_files.append(
        {"name": "sheet1.xml", "modified": "2026-12-01T20:52:16"}
    )

    findings = analyze_timestamps(metadata)

    assert len(findings) == 1
    assert findings[0].rule_id == "TS003"


def test_uniform_zip_timestamps():

    metadata = make_metadata()

    metadata.internal_files = [
        {"name": f"file{i}.xml", "modified": "1980-01-01T00:00:00"} for i in range(10)
    ]

    assert analyze_timestamps(metadata) == []


def test_pdf_date():

    result = parse_timestamp("D:20261101120000+03'00'")

    assert result is not None
    assert result.year == 2026
    assert result.utcoffset().total_seconds() == 10800


def test_exif_date():

    result = parse_timestamp("2026:11:01 12:00:00")

    assert result is not None
    assert result.month == 11


def test_invalid_date():

    assert parse_timestamp("invalid date") is None


def test_duplicate_entries():

    metadata = make_metadata()

    metadata.properties = {"archive": {"duplicate_entries": ["sheet1.xml"]}}

    findings = analyze_structure(metadata)

    assert any(item.rule_id == "ST001" for item in findings)


def test_hidden_sheets():

    metadata = make_metadata()

    metadata.properties = {"excel": {"hidden_sheets": ["BD"]}}

    findings = analyze_structure(metadata)

    assert any(item.rule_id == "ST003" for item in findings)


def test_macros():

    metadata = make_metadata()

    metadata.properties = {"has_macros": True}

    findings = analyze_structure(metadata)

    assert any(item.rule_id == "ST002" for item in findings)


def test_clean_structure():

    metadata = make_metadata()

    assert analyze_structure(metadata) == []


def test_duplicate_core_metadata():

    metadata = make_metadata()

    metadata.properties = {
        "core": {"description": "ChatGPT"},
        "xml_inspection": {
            "metadata_fields": [
                {
                    "source": "docProps/core.xml",
                    "field": "description",
                    "value": "ChatGPT",
                }
            ]
        },
    }

    findings = analyze_ai_markers(metadata)

    assert len(findings) == 1
