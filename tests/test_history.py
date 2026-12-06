from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    ScanResult,
    Severity,
)
from app.gui.history_store import (
    HistoryStore,
    restore_result,
)


def make_result():

    result = ScanResult(
        metadata=FileMetadata(
            filename="test.xlsx",
            extension=".xlsx",
            size_bytes=100,
            file_type=FileType.OFFICE,
        )
    )

    result.scan_completed = True
    result.integrity_verified = True

    result.add_finding(
        Finding(
            category=FindingCategory.SOFTWARE,
            severity=Severity.INFO,
            title="Python",
            description="Test",
            source="metadata",
            evidence="Python",
            rule_id="SW015",
        )
    )

    return result


def test_no_database_by_default(tmp_path):

    path = tmp_path / "history.sqlite3"

    store = HistoryStore(path)

    assert store.list_results() == []
    assert not path.exists()


def test_save_history(tmp_path):

    store = HistoryStore(tmp_path / "history.sqlite3")

    scan_id = store.save(make_result())

    assert scan_id > 0
    assert len(store.list_results()) == 1


def test_restore_result():

    original = make_result()

    restored = restore_result(original.to_dict())

    assert restored.to_dict() == (original.to_dict())


def test_history_persistence(tmp_path):

    path = tmp_path / "history.sqlite3"

    first = HistoryStore(path)

    scan_id = first.save(make_result())

    second = HistoryStore(path)

    restored = second.load(scan_id)

    assert restored.metadata.filename == "test.xlsx"
    assert restored.integrity_verified
    assert restored.software_markers_count == 1


def test_clear_history(tmp_path):

    store = HistoryStore(tmp_path / "history.sqlite3")

    scan_id = store.save(make_result())

    store.clear()

    assert store.list_results() == []
    assert store.load(scan_id) is None
