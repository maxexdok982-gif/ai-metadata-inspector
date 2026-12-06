import pytest
from pypdf import PdfWriter

from app.core.cleanup_service import (
    clean_file,
    preview_file,
)
from app.core.integrity import calculate_sha256
from app.gui.workers.cleaner_worker import CleanerWorker


def make_pdf(tmp_path):

    path = tmp_path / "sample.pdf"

    writer = PdfWriter()

    writer.add_blank_page(width=200, height=200)

    writer.add_metadata(
        {
            "/Author": "Test User",
            "/Creator": "ReportLab",
        }
    )

    writer.write(path)

    return path


def test_service_preview(tmp_path):

    source = make_pdf(tmp_path)

    changes = preview_file(source)

    assert len(changes) == 1
    assert changes[0]["field"] == "/Author"


def test_service_verification(tmp_path):

    source = make_pdf(tmp_path)

    destination = tmp_path / "cleaned.pdf"

    report = clean_file(source, destination, ["/Author"])

    assert report["original_preserved"]

    assert report["verification"]["integrity_verified"]

    assert report["verification"]["scan_completed"]


def test_service_original_unchanged(tmp_path):

    source = make_pdf(tmp_path)

    before = calculate_sha256(source)

    clean_file(source, tmp_path / "cleaned.pdf", ["/Author"])

    assert calculate_sha256(source) == before


@pytest.mark.parametrize("extension", [".jpg", ".png", ".heic", ".txt", ".exe"])
def test_unsupported_preview(extension, tmp_path):

    with pytest.raises(ValueError):
        preview_file(tmp_path / f"sample{extension}")


def test_unsupported_cleanup(tmp_path):

    with pytest.raises(ValueError):
        clean_file(tmp_path / "source.jpg", tmp_path / "output.jpg", [])


def test_worker_preview(qtbot, tmp_path):

    source = make_pdf(tmp_path)

    worker = CleanerWorker("preview", source)

    results = []

    worker.result_ready.connect(results.append)

    with qtbot.waitSignal(worker.finished, timeout=10000):
        worker.start()

    assert len(results) == 1
    assert results[0][0]["field"] == "/Author"


def test_worker_cleanup(qtbot, tmp_path):

    source = make_pdf(tmp_path)

    destination = tmp_path / "cleaned.pdf"

    worker = CleanerWorker("clean", source, destination, ["/Author"])

    results = []

    worker.result_ready.connect(results.append)

    with qtbot.waitSignal(worker.finished, timeout=10000):
        worker.start()

    assert len(results) == 1
    assert destination.exists()
    assert results[0]["original_preserved"]


def test_worker_invalid_operation(qtbot, tmp_path):

    worker = CleanerWorker("invalid", tmp_path / "sample.pdf")

    errors = []

    worker.error.connect(errors.append)

    with qtbot.waitSignal(worker.finished, timeout=10000):
        worker.start()

    assert len(errors) == 1
