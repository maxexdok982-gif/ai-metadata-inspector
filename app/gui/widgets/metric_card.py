from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QVBoxLayout,
)


class MetricCard(QFrame):
    def __init__(self, title, value="—", color="#E5E7EB", parent=None):

        super().__init__(parent)

        self.setObjectName("card")
        self.setMinimumHeight(100)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(16, 14, 16, 14)

        self.title_label = QLabel(title)

        self.title_label.setObjectName("metricTitle")

        self.value_label = QLabel(str(value))

        self.value_label.setObjectName("metricValue")

        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

        self.set_value(value, color)

    def set_value(self, value, color="#E5E7EB"):

        self.value_label.setText(str(value))

        self.value_label.setStyleSheet(f"color: {color};")
