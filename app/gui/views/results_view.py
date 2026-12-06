from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.gui.i18n import t
from app.gui.widgets.findings_table import FindingsTable
from app.gui.widgets.metric_card import MetricCard


class ResultsView(QWidget):
    export_requested = Signal()
    metadata_requested = Signal()
    cleaner_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.result = None

        layout = QVBoxLayout(self)

        layout.setSpacing(12)

        self.filename_label = QLabel("No document selected")

        self.filename_label.setObjectName("pageTitle")

        self.filename_label.setTextFormat(Qt.TextFormat.PlainText)

        self.status_label = QLabel("Select a file to begin analysis")

        self.status_label.setObjectName("subtitle")

        layout.addWidget(self.filename_label)
        layout.addWidget(self.status_label)

        grid = QGridLayout()

        grid.setSpacing(10)

        self.cards = {
            "ai": MetricCard("AI markers"),
            "software": MetricCard("Software markers"),
            "timestamps": MetricCard("Timestamp findings"),
            "structure": MetricCard("Structure findings"),
            "provenance": MetricCard("Provenance findings"),
            "integrity": MetricCard("Integrity"),
        }

        for index, card in enumerate(self.cards.values()):
            grid.addWidget(card, index // 3, index % 3)

        layout.addLayout(grid)

        findings_title = QLabel("Technical findings")

        findings_title.setStyleSheet("font-size: 17px; font-weight: 600;")

        layout.addWidget(findings_title)

        filters = QHBoxLayout()

        self.category_filter = QComboBox()

        self.category_filter.addItem(t("All categories"), "all")

        for category in (
            "ai_marker",
            "software",
            "timestamp",
            "structure",
            "integrity",
            "signature",
        ):
            self.category_filter.addItem(t(category), category)

        self.severity_filter = QComboBox()

        self.severity_filter.addItem(t("All levels"), "all")

        for level in ("info", "low", "medium", "high"):
            self.severity_filter.addItem(level.upper(), level)

        self.finding_search = QLineEdit()

        self.finding_search.setPlaceholderText(t("Search findings..."))

        filters.addWidget(self.category_filter)
        filters.addWidget(self.severity_filter)
        filters.addWidget(self.finding_search)

        layout.addLayout(filters)

        self.findings_table = FindingsTable()

        self.category_filter.currentIndexChanged.connect(self.apply_filters)

        self.severity_filter.currentIndexChanged.connect(self.apply_filters)

        self.finding_search.textChanged.connect(self.apply_filters)
        filters = QHBoxLayout()

        self.category_filter = QComboBox()

        self.category_filter.addItem(t("All categories"), "all")

        for category in (
            "ai_marker",
            "software",
            "timestamp",
            "structure",
            "integrity",
            "signature",
        ):
            self.category_filter.addItem(t(category), category)

        self.severity_filter = QComboBox()

        self.severity_filter.addItem(t("All levels"), "all")

        for level in ("info", "low", "medium", "high"):
            self.severity_filter.addItem(level.upper(), level)

        self.finding_search = QLineEdit()

        self.finding_search.setPlaceholderText(t("Search findings..."))

        filters.addWidget(self.category_filter)
        filters.addWidget(self.severity_filter)
        filters.addWidget(self.finding_search)

        layout.addLayout(filters)

        layout.addWidget(self.findings_table, stretch=1)

        self.conclusion = QLabel("")

        self.conclusion.setWordWrap(True)

        self.conclusion.setTextFormat(Qt.TextFormat.PlainText)

        layout.addWidget(self.conclusion)

        buttons = QHBoxLayout()

        buttons.addStretch()

        self.metadata_button = QPushButton("Raw metadata")

        self.export_button = QPushButton("Export report")

        self.export_button.setObjectName("primaryButton")

        self.metadata_button.setEnabled(False)
        self.export_button.setEnabled(False)

        self.metadata_button.clicked.connect(self.metadata_requested.emit)

        self.export_button.clicked.connect(self.export_requested.emit)
        self.cleaner_button = QPushButton("Metadata Cleaner")

        self.cleaner_button.clicked.connect(self.cleaner_requested.emit)

        buttons.addWidget(self.cleaner_button)
        buttons.addWidget(self.metadata_button)
        buttons.addWidget(self.export_button)

        layout.addLayout(buttons)

    def show_result(self, result):

        self.result = result

        self.filename_label.setText(result.metadata.filename)

        self.status_label.setText(
            f"Engine v{result.engine_version} | "
            f"{result.scan_duration}s | "
            f"{result.analysis_status}"
        )

        self.cards["ai"].set_value(
            result.ai_markers_count, "#FBBF24" if result.ai_markers_count else "#E5E7EB"
        )

        self.cards["software"].set_value(result.software_markers_count)

        self.cards["timestamps"].set_value(result.timestamp_findings_count)

        self.cards["structure"].set_value(result.structure_findings_count)

        self.cards["provenance"].set_value(result.provenance_findings_count)

        self.cards["integrity"].set_value(
            "OK" if result.integrity_verified else "Unverified",
            "#4ADE80" if result.integrity_verified else "#F87171",
        )

        self.apply_filters()

        if not result.scan_completed:
            message = (
                "Analysis incomplete. "
                "Review errors and limitations "
                "in the raw metadata."
            )

        elif result.ai_markers_count:
            message = (
                "AI-related references detected. Additional verification is required."
            )

        else:
            message = (
                "No known AI markers detected "
                "in the inspected metadata. "
                "This does not prove absence of AI."
            )

        self.conclusion.setText(t(message))

        self.metadata_button.setEnabled(True)
        self.export_button.setEnabled(True)

    def apply_filters(self, *args):

        if self.result is None:
            return

        category = self.category_filter.currentData()
        severity = self.severity_filter.currentData()

        query = self.finding_search.text().strip().casefold()

        filtered = []

        for finding in self.result.findings:
            if category != "all" and finding.category.value != category:
                continue

            if severity != "all" and finding.severity.value != severity:
                continue

            content = " ".join(
                str(value)
                for value in (
                    finding.rule_id,
                    finding.title,
                    finding.description,
                    finding.source,
                    finding.evidence,
                )
            ).casefold()

            if query and query not in content:
                continue

            filtered.append(finding)

        self.findings_table.set_findings(filtered)
