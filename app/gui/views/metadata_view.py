import json

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class MetadataView(QWidget):
    def __init__(self, parent=None):

        super().__init__(parent)

        layout = QVBoxLayout(self)

        title = QLabel("Raw metadata")

        title.setObjectName("pageTitle")

        layout.addWidget(title)

        self.editor = QPlainTextEdit()

        self.editor.setReadOnly(True)

        self.editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        layout.addWidget(self.editor, stretch=1)

        self.copy_button = QPushButton("Copy JSON")

        self.copy_button.clicked.connect(self.copy_metadata)

        layout.addWidget(self.copy_button)

    def show_result(self, result):

        content = json.dumps(result.to_dict(), ensure_ascii=False, indent=2)

        self.editor.setPlainText(content)

    def copy_metadata(self):

        QApplication.clipboard().setText(self.editor.toPlainText())
