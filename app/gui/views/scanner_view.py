from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.gui.i18n import t
from app.gui.widgets.drop_zone import DropZone


class ScannerView(QWidget):
    files_selected = Signal(list)
    result_selected = Signal(int)
    cancel_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        title = QLabel(t("Document analysis"))
        title.setObjectName("pageTitle")

        subtitle = QLabel(t("Offline forensic metadata inspection"))

        subtitle.setObjectName("subtitle")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.drop_zone = DropZone()

        self.drop_zone.files_selected.connect(self.files_selected.emit)

        layout.addWidget(self.drop_zone)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setTextVisible(False)

        layout.addWidget(self.progress)

        self.status = QLabel(t("Ready"))

        self.status.setTextFormat(Qt.TextFormat.PlainText)

        layout.addWidget(self.status)

        self.cancel_button = QPushButton(t("Cancel scan"))

        self.cancel_button.setEnabled(False)

        self.cancel_button.clicked.connect(self.cancel_requested.emit)

        layout.addWidget(self.cancel_button)

        self.file_list = QListWidget()

        self.file_list.itemDoubleClicked.connect(self.open_result)

        layout.addWidget(self.file_list, stretch=1)

    def set_running(self, running):

        self.drop_zone.setEnabled(not running)
        self.cancel_button.setEnabled(running)

        if running:
            self.progress.setValue(0)
            self.cancel_button.setText(t("Cancel scan"))

    def open_result(self, item):

        index = self.file_list.row(item)

        self.result_selected.emit(index)

    def update_progress(self, completed, total, filename):

        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(completed)

        self.status.setText(f"{completed}/{total} | {filename}")

    def add_result(self, result):

        status = t("Completed" if result.scan_completed else "Partial")

        self.file_list.addItem(
            f"{status} | {result.metadata.filename} | {result.findings_count} findings"
        )
