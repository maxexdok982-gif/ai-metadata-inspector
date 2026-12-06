from threading import Event

from PySide6.QtCore import QObject, Signal, Slot

from app.core.scanner import scan_file


class ScanWorker(QObject):
    progress = Signal(int, int, str)
    result_ready = Signal(object)
    error = Signal(str)
    finished = Signal()

    def __init__(self, files):

        super().__init__()

        self.files = list(files)
        self.cancel_event = Event()

    def request_cancel(self):
        """Потокобезопасный запрос отмены."""

        self.cancel_event.set()

    @Slot()
    def run(self):

        total = len(self.files)

        try:
            for index, path in enumerate(self.files, start=1):
                if self.cancel_event.is_set():
                    break

                self.progress.emit(index - 1, total, str(path))

                try:
                    result = scan_file(path)

                    self.result_ready.emit(result)

                except Exception as error:
                    self.error.emit(f"{path}: {error}")

                self.progress.emit(index, total, str(path))

        finally:
            self.finished.emit()
