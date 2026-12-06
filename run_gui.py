import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.gui.main_window import MainWindow
from app.version import APP_NAME, APP_VERSION


def main():

    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    app.setApplicationVersion("0.3.0")
    app.setOrganizationName("Metadata Inspector")

    style_path = Path(__file__).resolve().parent / "app" / "gui" / "styles" / "dark.qss"

    if style_path.exists():
        app.setStyleSheet(style_path.read_text(encoding="utf-8"))

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
