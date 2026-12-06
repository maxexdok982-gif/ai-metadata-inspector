from pathlib import Path
from zipfile import ZipFile, is_zipfile

from app.core.models import FileType


def detect_file_type(file_path: str | Path) -> FileType:
    """Определяет формат файла по сигнатуре и структуре."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    with path.open("rb") as file:
        header = file.read(1024)

    # PDF
    if b"%PDF-" in header:
        return FileType.PDF

    # PNG
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return FileType.IMAGE

    # JPEG
    if header.startswith(b"\xff\xd8\xff"):
        return FileType.IMAGE

    # GIF
    if header.startswith((b"GIF87a", b"GIF89a")):
        return FileType.IMAGE

    # WEBP
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return FileType.IMAGE

    # TIFF
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return FileType.IMAGE

    # BMP
    if header.startswith(b"BM"):
        return FileType.IMAGE

    # Office Open XML
    if is_zipfile(path):
        with ZipFile(path, "r") as archive:
            names = set(archive.namelist())

            if "[Content_Types].xml" not in names:
                return FileType.UNKNOWN

            office_entries = (
                "word/document.xml",
                "xl/workbook.xml",
                "ppt/presentation.xml",
            )

            if any(entry in names for entry in office_entries):
                return FileType.OFFICE
    heif_brands = {
        b"heic",
        b"heix",
        b"hevc",
        b"hevx",
        b"heim",
        b"heis",
        b"hevm",
        b"hevs",
        b"mif1",
        b"msf1",
    }

    if len(header) >= 12 and header[4:8] == b"ftyp" and header[8:12] in heif_brands:
        return FileType.IMAGE

    return FileType.UNKNOWN
