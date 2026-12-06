from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths


def get_data_directory() -> Path:

    return Path(
        QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppLocalDataLocation
        )
    )


class AppSettings:
    def __init__(self, path=None):

        if path is not None:
            self.storage = QSettings(str(path), QSettings.Format.IniFormat)

        else:
            self.storage = QSettings("Metadata Inspector", "AI Metadata Inspector")

    @property
    def history_enabled(self) -> bool:

        return self.storage.value("history/enabled", False, type=bool)

    @history_enabled.setter
    def history_enabled(self, value):

        self.storage.setValue("history/enabled", bool(value))

        self.storage.sync()

    @property
    def language(self) -> str:

        value = self.storage.value("interface/language", "en", type=str)

        return value if value in ("en", "ru") else "en"

    @language.setter
    def language(self, value):

        if value not in ("en", "ru"):
            raise ValueError("Unsupported language")

        self.storage.setValue("interface/language", value)

        self.storage.sync()
