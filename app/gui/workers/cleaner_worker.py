from PySide6.QtCore import QThread, Signal

from app.core.cleanup_service import (
    clean_file,
    preview_file,
)


class CleanerWorker(QThread):
    result_ready = Signal(object)
    error = Signal(str)

    def __init__(self, operation, source, destination=None, fields=None, parent=None):

        super().__init__(parent)

        self.operation = operation
        self.source = source
        self.destination = destination
        self.fields = list(fields or [])

    def run(self):

        try:
            if self.operation == "preview":
                result = preview_file(self.source)

            elif self.operation == "clean":
                result = clean_file(self.source, self.destination, self.fields)

            else:
                raise ValueError("Unknown operation")

            self.result_ready.emit(result)

        except Exception as error:
            self.error.emit(str(error))
