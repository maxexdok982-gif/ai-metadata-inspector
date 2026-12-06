from PIL import Image

from app.core.scanner import scan_file
from app.gui.main_window import MainWindow
from app.gui.settings import AppSettings
from app.gui.widgets.metric_card import MetricCard
from app.gui.workers.scan_worker import ScanWorker


def make_window(qtbot, tmp_path):

    settings = AppSettings(tmp_path / "settings.ini")

    window = MainWindow(settings=settings, history_path=tmp_path / "history.sqlite3")

    qtbot.addWidget(window)

    return window


def test_main_window(qtbot, tmp_path):

    window = make_window(qtbot, tmp_path)

    assert window.pages.count() == 5
    assert window.pages.currentIndex() == 0


def test_navigation(qtbot, tmp_path):

    window = make_window(qtbot, tmp_path)

    for index in range(5):
        window.show_page(index)

        assert window.pages.currentIndex() == index


def test_metric_card(qtbot):

    card = MetricCard("Test")

    qtbot.addWidget(card)

    card.set_value(42)

    assert card.value_label.text() == "42"


def test_worker_cancelled_before_start(qtbot):

    worker = ScanWorker(["nonexistent.xlsx"])

    results = []
    errors = []

    worker.result_ready.connect(results.append)
    worker.error.connect(errors.append)

    worker.request_cancel()

    with qtbot.waitSignal(worker.finished):
        worker.run()

    assert results == []
    assert errors == []


def test_gui_scan(qtbot, tmp_path):

    window = make_window(qtbot, tmp_path)

    path = tmp_path / "sample.png"

    Image.new("RGB", (20, 20)).save(path)

    window.start_scan([str(path)])

    qtbot.waitUntil(lambda: window.thread is None, timeout=10000)

    assert len(window.results) == 1

    assert window.current_result.integrity_verified

    assert window.pages.currentIndex() == 1

    # История отключена по умолчанию
    assert not window.history_store.path.exists()


def test_gui_history(qtbot, tmp_path):

    window = make_window(qtbot, tmp_path)

    window.settings.history_enabled = True

    path = tmp_path / "sample.png"

    Image.new("RGB", (20, 20)).save(path)

    result = scan_file(path)

    window.handle_result(result)

    rows = window.history_store.list_results()

    assert len(rows) == 1

    window.open_history_result(rows[0]["id"])

    assert window.current_result.metadata.filename == ("sample.png")

    assert window.pages.currentIndex() == 1
