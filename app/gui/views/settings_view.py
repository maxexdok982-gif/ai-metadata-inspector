from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.gui.i18n import t


class SettingsView(QWidget):
    def __init__(self, settings, parent=None):

        super().__init__(parent)

        self.settings = settings

        layout = QVBoxLayout(self)

        title = QLabel(t("Settings"))
        title.setObjectName("pageTitle")

        layout.addWidget(title)

        # Настройки конфиденциальности

        privacy_card = QFrame()
        privacy_card.setObjectName("card")

        privacy_layout = QVBoxLayout(privacy_card)

        self.history_checkbox = QCheckBox(t("Enable local scan history"))

        self.history_checkbox.setChecked(settings.history_enabled)

        self.history_checkbox.toggled.connect(self.change_history)

        description = QLabel(
            t("History is stored locally and may contain confidential metadata.")
        )

        description.setWordWrap(True)
        description.setObjectName("subtitle")

        privacy_layout.addWidget(self.history_checkbox)

        privacy_layout.addWidget(description)

        layout.addWidget(privacy_card)

        # Язык интерфейса

        language_card = QFrame()
        language_card.setObjectName("card")

        language_layout = QVBoxLayout(language_card)

        language_layout.addWidget(QLabel(t("Interface language")))

        self.language_combo = QComboBox()

        self.language_combo.addItem("English", "en")

        self.language_combo.addItem("Русский", "ru")

        index = self.language_combo.findData(settings.language)

        self.language_combo.setCurrentIndex(index)

        self.language_combo.currentIndexChanged.connect(self.change_language)

        language_layout.addWidget(self.language_combo)

        self.restart_label = QLabel(t("Restart application to apply language"))

        self.restart_label.setWordWrap(True)

        self.restart_label.setStyleSheet("color: #FBBF24;")

        self.restart_label.hide()

        language_layout.addWidget(self.restart_label)

        layout.addWidget(language_card)

        layout.addStretch()

    def change_history(self, enabled):

        self.settings.history_enabled = enabled

    def change_language(self, index):

        self.settings.language = self.language_combo.itemData(index)

        self.restart_label.show()
