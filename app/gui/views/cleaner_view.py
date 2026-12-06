import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from app.gui.i18n import t
from app.gui.workers.cleaner_worker import CleanerWorker


class CleanerDialog(QDialog):
    def __init__(self, parent=None):

        super().__init__(parent)

        self.setWindowTitle(t("Metadata Cleaner"))

        self.resize(750, 600)

        self.source = None
        self.fields = {}
        self.worker = None
        self.operation = None

        self.layout = QVBoxLayout(self)

        title = QLabel(t("Personal metadata cleanup"))

        title.setObjectName("pageTitle")

        self.layout.addWidget(title)

        description = QLabel(
            t("A separate copy is created. The original file is preserved.")
        )

        description.setWordWrap(True)

        self.layout.addWidget(description)

        self.select_button = QPushButton(t("Select documents"))

        self.select_button.clicked.connect(self.select_file)

        self.layout.addWidget(self.select_button)

        self.filename = QLabel(t("No document selected"))

        self.filename.setTextFormat(Qt.TextFormat.PlainText)

        self.filename.setWordWrap(True)

        self.layout.addWidget(self.filename)

        self.fields_layout = QVBoxLayout()

        self.layout.addLayout(self.fields_layout)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)

        self.layout.addWidget(self.output, stretch=1)

        self.clean_button = QPushButton(t("Save cleaned copy"))

        self.clean_button.setObjectName("primaryButton")

        self.clean_button.setEnabled(False)

        self.clean_button.clicked.connect(self.clean)

        self.layout.addWidget(self.clean_button)

    def clear_fields(self):

        self.fields.clear()

        while self.fields_layout.count():
            item = self.fields_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def select_file(self):

        path, _ = QFileDialog.getOpenFileName(
            self, t("Select documents"), "", "Documents (*.docx *.xlsx *.pptx *.pdf)"
        )

        if path:
            self.load_file(path)

    def load_file(self, path):

        if self.worker is not None:
            return

        self.clear_fields()

        self.source = Path(path)

        self.filename.setText(str(self.source))

        self.start_worker("preview")

    def start_worker(self, operation, destination=None, fields=None):

        if self.worker is not None:
            return

        self.operation = operation

        self.select_button.setEnabled(False)
        self.clean_button.setEnabled(False)

        for checkbox in self.fields.values():
            checkbox.setEnabled(False)

        self.output.setPlainText(t("Processing..."))

        self.worker = CleanerWorker(
            operation=operation,
            source=self.source,
            destination=destination,
            fields=fields,
            parent=self,
        )

        self.worker.result_ready.connect(self.handle_result)

        self.worker.error.connect(self.handle_error)

        self.worker.finished.connect(self.worker_finished)

        self.worker.finished.connect(self.worker.deleteLater)

        self.worker.start()

    def handle_result(self, result):

        if self.operation == "preview":
            self.show_preview(result)

        else:
            self.output.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))

            self.clear_fields()

    def show_preview(self, changes):

        for change in changes:
            field = change["field"]

            if field in self.fields:
                continue

            checkbox = QCheckBox(f"{field}: {change['value']}")

            checkbox.setChecked(False)
            checkbox.setEnabled(False)

            checkbox.toggled.connect(self.update_button)

            self.fields[field] = checkbox

            self.fields_layout.addWidget(checkbox)

        self.output.setPlainText(
            json.dumps(changes, ensure_ascii=False, indent=2)
            if changes
            else t("No eligible fields")
        )

    def handle_error(self, message):

        self.output.setPlainText(message)

        if self.operation == "preview":
            self.source = None

            self.clear_fields()

    def worker_finished(self):

        self.worker = None

        self.select_button.setEnabled(True)

        for checkbox in self.fields.values():
            checkbox.setEnabled(True)

        self.update_button()

    def update_button(self, *args):

        self.clean_button.setEnabled(
            self.worker is None
            and self.source is not None
            and any(checkbox.isChecked() for checkbox in self.fields.values())
        )

    def clean(self):

        if self.source is None:
            return

        selected = [
            field for field, checkbox in self.fields.items() if checkbox.isChecked()
        ]

        if not selected:
            return

        destination, _ = QFileDialog.getSaveFileName(
            self,
            t("Save cleaned copy"),
            str(
                self.source.with_name(
                    self.source.stem + "_cleaned" + self.source.suffix
                )
            ),
            f"Document (*{self.source.suffix})",
        )

        if destination:
            self.start_worker("clean", destination, selected)

    def reject(self):

        if self.worker is not None:
            return

        super().reject()

    def closeEvent(self, event):

        if self.worker is not None:
            event.ignore()
            return

        event.accept()
