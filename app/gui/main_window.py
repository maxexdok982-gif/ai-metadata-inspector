from pathlib import Path

from PySide6.QtCore import QThread
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.gui.history_store import HistoryStore
from app.gui.i18n import (
    set_language,
    t,
    translate_widgets,
)
from app.gui.settings import AppSettings, get_data_directory
from app.gui.views.cleaner_view import CleanerDialog
from app.gui.views.history_view import HistoryView
from app.gui.views.metadata_view import MetadataView
from app.gui.views.results_view import ResultsView
from app.gui.views.scanner_view import ScannerView
from app.gui.views.settings_view import SettingsView
from app.gui.workers.scan_worker import ScanWorker
from app.reports.html_report import export_html
from app.reports.json_report import export_json
from app.version import (
    APP_NAME,
    APP_VERSION,
    ENGINE_VERSION,
)


class MainWindow(QMainWindow):
    def __init__(self, settings=None, history_path=None):

        super().__init__()

        self.settings = settings if settings is not None else AppSettings()

        set_language(self.settings.language)

        self.history_store = HistoryStore(
            history_path
            if history_path is not None
            else get_data_directory() / "history.sqlite3"
        )
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        version = QLabel(f"Desktop v{APP_VERSION}")

        self.resize(1280, 820)
        self.setMinimumSize(850, 600)

        self.results = []
        self.current_result = None

        self.thread = None
        self.worker = None

        self.cancel_requested = False

        root = QWidget()
        self.setCentralWidget(root)

        root_layout = QHBoxLayout(root)

        root_layout.setContentsMargins(0, 0, 0, 0)

        root_layout.setSpacing(0)

        # Боковая панель

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        sidebar_layout = QVBoxLayout(sidebar)

        sidebar_layout.setContentsMargins(16, 22, 16, 16)

        brand = QLabel("METADATA\nINSPECTOR")
        brand.setObjectName("brand")

        sidebar_layout.addWidget(brand)

        version = QLabel(f"Desktop v{APP_VERSION}")
        version.setObjectName("subtitle")

        sidebar_layout.addWidget(version)
        sidebar_layout.addSpacing(25)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        self.nav_buttons = []

        for index, name in enumerate(
            [
                "Scanner",
                "Results",
                "Raw metadata",
                "History",
                "Settings",
            ]
        ):
            button = QPushButton(t(name))

            button.setObjectName("navButton")
            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False, page=index: self.show_page(page)
            )

            self.nav_group.addButton(button)
            self.nav_buttons.append(button)

            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch()

        privacy = QLabel("OFFLINE\nREAD-ONLY\nSHA-256")

        privacy.setStyleSheet("color: #4ADE80; font-size: 12px;")

        sidebar_layout.addWidget(privacy)

        # Страницы приложения

        self.pages = QStackedWidget()

        self.scanner_view = ScannerView()
        self.results_view = ResultsView()
        self.metadata_view = MetadataView()

        self.history_view = HistoryView(self.history_store)

        self.settings_view = SettingsView(self.settings)

        for page in (
            self.scanner_view,
            self.results_view,
            self.metadata_view,
            self.history_view,
            self.settings_view,
        ):
            self.pages.addWidget(page)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.pages, stretch=1)

        # Сигналы

        self.scanner_view.files_selected.connect(self.start_scan)

        self.scanner_view.result_selected.connect(self.open_result)

        self.scanner_view.cancel_requested.connect(self.cancel_scan)

        self.results_view.export_requested.connect(self.export_current_result)

        self.results_view.metadata_requested.connect(lambda: self.show_page(2))
        self.results_view.cleaner_requested.connect(self.open_cleaner)
        self.history_view.result_requested.connect(self.open_history_result)

        translate_widgets(self)

        self.statusBar().showMessage(t("Ready") + f" | Engine v{ENGINE_VERSION}")

        self.show_page(0)

    def show_page(self, index):

        if not 0 <= index < self.pages.count():
            return

        self.pages.setCurrentIndex(index)

        self.nav_buttons[index].setChecked(True)

        if index == 3:
            self.history_view.refresh()

    def start_scan(self, files):

        if self.thread is not None:
            return

        if not files:
            return

        self.cancel_requested = False

        self.show_page(0)

        self.scanner_view.set_running(True)

        self.thread = QThread(self)
        self.worker = ScanWorker(files)

        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)

        self.worker.progress.connect(self.scanner_view.update_progress)

        self.worker.result_ready.connect(self.handle_result)

        self.worker.error.connect(self.handle_error)

        self.worker.finished.connect(self.thread.quit)

        self.worker.finished.connect(self.worker.deleteLater)

        self.thread.finished.connect(self.scan_finished)

        self.thread.finished.connect(self.thread.deleteLater)

        self.statusBar().showMessage(t("Scanning documents..."))

        self.thread.start()

    def cancel_scan(self):

        if self.worker is None:
            return

        self.cancel_requested = True

        self.worker.request_cancel()

        self.scanner_view.cancel_button.setEnabled(False)

        self.scanner_view.cancel_button.setText(t("Cancelling..."))

        self.statusBar().showMessage(t("Cancelling..."))

    def display_result(self, result):

        self.current_result = result

        self.results_view.show_result(result)
        self.metadata_view.show_result(result)

        translate_widgets(self.results_view)

    def handle_result(self, result):

        self.results.append(result)

        self.scanner_view.add_result(result)

        self.display_result(result)

        # Запись только при разрешённой истории

        if self.settings.history_enabled:
            try:
                self.history_store.save(result)

            except Exception as error:
                QMessageBox.warning(self, t("History error"), str(error))

    def handle_error(self, message):

        self.statusBar().showMessage(message)

    def scan_finished(self):

        self.worker = None
        self.thread = None

        self.scanner_view.set_running(False)

        message = t("Scan stopped" if self.cancel_requested else "Scan finished")

        self.statusBar().showMessage(message)

        self.scanner_view.status.setText(message)

        self.scanner_view.cancel_button.setText(t("Cancel scan"))

        if self.current_result is not None:
            self.show_page(1)

    def open_result(self, index):

        if not 0 <= index < len(self.results):
            return

        self.display_result(self.results[index])

        self.show_page(1)

    def open_history_result(self, scan_id):

        try:
            result = self.history_store.load(scan_id)

            if result is None:
                return

            self.display_result(result)
            self.show_page(1)

        except Exception as error:
            QMessageBox.warning(self, t("History error"), str(error))

    def export_current_result(self):

        if self.current_result is None:
            return

        directory = QFileDialog.getExistingDirectory(
            self, t("Select report directory"), str(Path.home())
        )

        if not directory:
            return

        try:
            json_path = export_json(self.current_result, directory)

            html_path = export_html(self.current_result, directory)

            QMessageBox.information(
                self, t("Reports exported"), f"JSON:\n{json_path}\n\nHTML:\n{html_path}"
            )

        except Exception as error:
            QMessageBox.critical(self, t("Export error"), str(error))

    def closeEvent(self, event):

        if self.thread is not None:
            QMessageBox.information(
                self, t("Scan running"), t("Complete the current scan before closing")
            )

            event.ignore()
            return

        event.accept()

    def open_cleaner(self):

        dialog = CleanerDialog(self)

        dialog.exec()
