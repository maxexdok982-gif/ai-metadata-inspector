from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from app.gui.i18n import t


class DropZone(QFrame):
    files_selected = Signal(list)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setProperty("dragging", False)

        self.setMinimumHeight(190)

        layout = QVBoxLayout(self)

        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.setSpacing(12)

        title = QLabel("Drag & Drop documents")

        title.setStyleSheet("font-size: 22px; font-weight: 600;")

        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Excel · Word · PowerPoint · PDF · Images")

        subtitle.setObjectName("subtitle")

        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.select_button = QPushButton("Select files")

        self.select_button.setObjectName("primaryButton")

        self.select_button.clicked.connect(self.select_files)

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addWidget(self.select_button, alignment=Qt.AlignmentFlag.AlignCenter)

    def select_files(self):

        files, _ = QFileDialog.getOpenFileNames(
            self,
            t("Select documents"),
            "",
            (
                "Supported documents "
                "(*.xlsx *.xlsm *.xltx *.xltm "
                "*.docx *.docm *.pptx *.pptm "
                "*.pdf *.png *.jpg *.jpeg "
                "*.webp *.gif *.bmp *.tif *.tiff);;"
                "All files (*)"
            ),
        )

        if files:
            self.files_selected.emit(files)

    def update_drag_state(self, active):

        self.setProperty("dragging", active)

        self.style().unpolish(self)
        self.style().polish(self)

        self.update()

    def dragEnterEvent(self, event):

        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.update_drag_state(True)

        else:
            event.ignore()

    def dragLeaveEvent(self, event):

        self.update_drag_state(False)
        event.accept()

    def dropEvent(self, event):

        self.update_drag_state(False)

        files = []

        for url in event.mimeData().urls():
            if not url.isLocalFile():
                continue

            path = Path(url.toLocalFile())

            if path.is_file():
                files.append(str(path))

        if files:
            self.files_selected.emit(files)
            event.acceptProposedAction()

        else:
            event.ignore()
