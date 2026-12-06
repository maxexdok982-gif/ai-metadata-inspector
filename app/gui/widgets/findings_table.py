from html import escape
from typing import ClassVar

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
)


class FindingsTable(QTableWidget):
    COLORS: ClassVar[dict[str, str]] = {
        "info": "#60A5FA",
        "low": "#FBBF24",
        "medium": "#FB923C",
        "high": "#F87171",
    }

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setColumnCount(5)

        self.setHorizontalHeaderLabels(
            [
                "Rule",
                "Severity",
                "Finding",
                "Source",
                "Evidence",
            ]
        )

        self.setAlternatingRowColors(True)

        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        self.verticalHeader().setVisible(False)

        header = self.horizontalHeader()

        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)

        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

    def set_findings(self, findings):

        self.setSortingEnabled(False)

        self.setRowCount(len(findings))

        for row, finding in enumerate(findings):
            values = [
                finding.rule_id,
                finding.severity.value.upper(),
                finding.title,
                finding.source,
                finding.evidence,
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))

                item.setToolTip(f"<pre>{escape(str(value))}</pre>")

                if column == 1:
                    color = self.COLORS.get(finding.severity.value, "#E5E7EB")

                    item.setForeground(QColor(color))

                self.setItem(row, column, item)

        self.resizeRowsToContents()

        self.setSortingEnabled(True)
