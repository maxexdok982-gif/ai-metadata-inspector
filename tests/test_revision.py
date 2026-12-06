from app.analyzers.revision import analyze_revision
from app.core.models import FileMetadata, FileType


def make_metadata():
    return FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=1024,
        file_type=FileType.OFFICE,
    )


def test_empty_revision():
    result = analyze_revision(make_metadata())

    assert result["revision"] is None
    assert result["dominant_timestamp"] is None
    assert result["unusual_internal_entries"] == []


def test_revision_properties():
    metadata = make_metadata()

    metadata.properties = {
        "core": {
            "revision": "7",
            "creator": "Test Author",
            "lastModifiedBy": "Test Editor",
        },
        "application": {
            "TotalTime": "25",
        },
    }

    result = analyze_revision(metadata)

    assert result["revision"] == "7"
    assert result["editing_time_minutes"] == "25"
    assert result["creator"] == "Test Author"
    assert result["last_modified_by"] == "Test Editor"


def test_document_timestamps():
    metadata = make_metadata()

    metadata.created_at = "2026-01-01T10:00:00Z"
    metadata.modified_at = "2026-01-02T10:00:00Z"

    result = analyze_revision(metadata)

    assert result["created_at"] == metadata.created_at
    assert result["modified_at"] == metadata.modified_at


def test_dominant_timestamp():
    metadata = make_metadata()

    metadata.internal_files = [
        {
            "name": f"file{i}.xml",
            "modified": "2026-01-01",
        }
        for i in range(5)
    ]

    result = analyze_revision(metadata)

    assert result["dominant_timestamp"] == "2026-01-01"
    assert result["internal_timestamps"]["2026-01-01"] == 5


def test_unusual_internal_entry():
    metadata = make_metadata()

    metadata.internal_files = [
        {
            "name": f"file{i}.xml",
            "modified": "2026-01-01",
        }
        for i in range(4)
    ]

    metadata.internal_files.append(
        {
            "name": "changed.xml",
            "modified": "2026-02-01",
        }
    )

    result = analyze_revision(metadata)

    assert result["unusual_internal_entries"] == ["changed.xml"]


def test_revision_limitations():
    result = analyze_revision(make_metadata())

    assert len(result["limitations"]) >= 3
