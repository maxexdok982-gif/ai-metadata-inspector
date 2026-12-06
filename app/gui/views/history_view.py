from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.gui.i18n import t


class HistoryView(QWidget):
    result_requested = Signal(int)

    def __init__(self, store, parent=None):

        super().__init__(parent)

        self.store = store

        layout = QVBoxLayout(self)

        title = QLabel(t("Scan history"))
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        self.table = QTableWidget(0, 5)

        self.table.setHorizontalHeaderLabels(
            [
                "Date (UTC)",
                "File",
                "Status",
                "AI",
                "Findings",
            ]
        )

        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        self.table.verticalHeader().setVisible(False)

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.cellDoubleClicked.connect(self.open_selected)

        layout.addWidget(self.table)

        buttons = QHBoxLayout()

        refresh = QPushButton(t("Refresh"))
        refresh.clicked.connect(self.refresh)

        open_button = QPushButton(t("Open result"))
        open_button.clicked.connect(self.open_selected)

        clear = QPushButton(t("Clear history"))
        clear.clicked.connect(self.clear_history)

        buttons.addWidget(refresh)
        buttons.addWidget(clear)
        buttons.addStretch()
        buttons.addWidget(open_button)

        layout.addLayout(buttons)

    def refresh(self):

        try:
            rows = self.store.list_results()

            self.table.setRowCount(len(rows))

            for index, row in enumerate(rows):
                values = [
                    row["scanned_at"][:19].replace("T", " "),
                    row["filename"],
                    row["status"],
                    row["ai_markers"],
                    row["findings"],
                ]

                for column, value in enumerate(values):
                    item = QTableWidgetItem(str(value))

                    item.setData(Qt.ItemDataRole.UserRole, row["id"])

                    self.table.setItem(index, column, item)

        except Exception as error:
            QMessageBox.warning(self, t("History error"), str(error))

    def open_selected(self, *args):

        row = self.table.currentRow()

        if row < 0:
            return

        item = self.table.item(row, 0)

        if item is not None:
            scan_id = item.data(Qt.ItemDataRole.UserRole)

            self.result_requested.emit(scan_id)

    def clear_history(self):

        answer = QMessageBox.question(
            self, t("Clear history"), t("Delete all saved scan results?")
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        try:
            self.store.clear()
            self.refresh()

        except Exception as error:
            QMessageBox.warning(self, t("History error"), str(error))
