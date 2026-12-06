from collections import Counter
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from defusedxml import ElementTree as ET
from PIL import Image

from app.core.models import FileMetadata, FileType
from app.parsers.provenance import inspect_provenance_bytes
from app.parsers.xml_inspector import inspect_xml_archive

# Ограничения для защиты от ZIP-бомб
MAX_XML_SIZE = 16 * 1024 * 1024
MAX_IMAGE_SIZE = 32 * 1024 * 1024
MAX_ARCHIVE_SIZE = 256 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 10000


def local_name(tag: str) -> str:
    """Удаляет namespace из имени XML-тега."""
    return tag.split("}")[-1]


def read_xml(archive: ZipFile, name: str):
    """Безопасное чтение XML без распаковки на диск."""

    info = archive.getinfo(name)

    if info.file_size > MAX_XML_SIZE:
        raise ValueError(f"XML too large: {name}")

    return ET.fromstring(archive.read(info))


def extract_properties(root) -> dict:
    """Извлекает свойства XML-документа."""

    properties = {}

    for element in root:
        name = local_name(element.tag)
        value = " ".join(text.strip() for text in element.itertext() if text.strip())

        if value:
            properties[name] = value

    return properties


def extract_custom_properties(root) -> dict:
    """Извлекает пользовательские свойства Office."""

    properties = {}

    for element in root:
        name = element.attrib.get("name", "")

        value = " ".join(text.strip() for text in element.itertext() if text.strip())

        if name:
            properties[name] = value

    return properties


def detect_office_format(names: set[str]) -> str:
    """Определяет семейство документа Office."""

    if "xl/workbook.xml" in names:
        return "Excel"

    if "word/document.xml" in names:
        return "Word"

    if "ppt/presentation.xml" in names:
        return "PowerPoint"

    return "Unknown Office"


def extract_zip_metadata(archive: ZipFile) -> list[dict]:
    """Получает технические свойства элементов ZIP."""

    results = []

    for info in archive.infolist():
        if info.is_dir():
            continue

        results.append(
            {
                "name": info.filename,
                "modified": datetime(*info.date_time).isoformat(),
                "size": info.file_size,
                "compressed_size": info.compress_size,
                "compression_method": info.compress_type,
                "crc32": f"{info.CRC:08x}",
                "create_system": info.create_system,
                "create_version": info.create_version,
                "extract_version": info.extract_version,
                "flag_bits": info.flag_bits,
                "external_attr": info.external_attr,
                "extra_field_size": len(info.extra),
                "encrypted": bool(info.flag_bits & 1),
            }
        )

    return results


def extract_excel_structure(archive: ZipFile, names: set[str]) -> dict:
    """Извлекает структуру книги Excel."""

    root = read_xml(archive, "xl/workbook.xml")

    sheets = []

    for element in root.iter():
        if local_name(element.tag) != "sheet":
            continue

        sheets.append(
            {
                "name": element.attrib.get("name"),
                "sheet_id": element.attrib.get("sheetId"),
                "state": element.attrib.get("state", "visible"),
            }
        )

    return {
        "sheets": sheets,
        "sheet_count": len(sheets),
        "hidden_sheets": [
            sheet["name"]
            for sheet in sheets
            if sheet["state"] in ("hidden", "veryHidden")
        ],
        "has_macros": any(name.lower().endswith("vbaproject.bin") for name in names),
        "has_shared_strings": "xl/sharedStrings.xml" in names,
        "has_styles": "xl/styles.xml" in names,
        "external_links": sorted(
            name
            for name in names
            if name.startswith("xl/externalLinks/") and not name.endswith("/")
        ),
        "comments": sorted(
            name
            for name in names
            if name.startswith(("xl/comments", "xl/threadedComments/"))
            and name.endswith(".xml")
        ),
    }


def safe_metadata_value(value):
    """Преобразует метаданные в JSON-совместимый вид."""

    if isinstance(value, bytes):
        return {"type": "bytes", "size": len(value)}

    if isinstance(value, dict):
        return {str(key): safe_metadata_value(item) for key, item in value.items()}

    if isinstance(value, (list, tuple)):
        return [safe_metadata_value(item) for item in value]

    if isinstance(value, (str, int, float, bool, type(None))):
        return value

    return str(value)


def extract_embedded_images(archive: ZipFile, names: set[str]) -> list[dict]:
    """Анализирует метаданные встроенных изображений."""

    images = []

    supported_extensions = (
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".gif",
        ".tiff",
        ".tif",
        ".bmp",
    )

    media_prefixes = ("xl/media/", "word/media/", "ppt/media/", "docProps/")

    for name in sorted(names):
        if not name.startswith(media_prefixes):
            continue

        if not name.lower().endswith(supported_extensions):
            continue

        info = archive.getinfo(name)

        image_data = {
            "source": name,
            "size_bytes": info.file_size,
        }

        if info.file_size > MAX_IMAGE_SIZE:
            image_data["error"] = "Image size limit"
            images.append(image_data)
            continue

        try:
            raw_image = archive.read(info)

            image_data["provenance"] = inspect_provenance_bytes(raw_image)

            with Image.open(BytesIO(raw_image)) as image:
                image_data.update(
                    {
                        "format": image.format,
                        "width": image.width,
                        "height": image.height,
                        "mode": image.mode,
                        "metadata": safe_metadata_value(image.info),
                        "exif": safe_metadata_value(dict(image.getexif())),
                    }
                )

        except Exception as error:
            image_data["error"] = str(error)

        images.append(image_data)

    return images


def parse_office(file_path: str | Path) -> FileMetadata:
    """Главный парсер современных документов Office."""

    path = Path(file_path)

    metadata = FileMetadata(
        filename=path.name,
        extension=path.suffix.lower(),
        size_bytes=path.stat().st_size,
        file_type=FileType.OFFICE,
    )

    with ZipFile(path, "r") as archive:
        entries = archive.infolist()

        # Защита от чрезмерно больших архивов
        if len(entries) > MAX_ARCHIVE_ENTRIES:
            raise ValueError("Too many archive entries")

        total_size = sum(entry.file_size for entry in entries)

        if total_size > MAX_ARCHIVE_SIZE:
            raise ValueError("Archive size limit exceeded")

        names = set(archive.namelist())

        metadata.properties["office_format"] = detect_office_format(names)

        metadata.properties["archive"] = {
            "entry_count": len(entries),
            "uncompressed_size": total_size,
            "comment": archive.comment.decode("utf-8", errors="replace"),
            "duplicate_entries": [
                name for name, count in Counter(archive.namelist()).items() if count > 1
            ],
        }

        # Основные метаданные документа
        if "docProps/core.xml" in names:
            root = read_xml(archive, "docProps/core.xml")

            core = extract_properties(root)

            metadata.properties["core"] = core

            metadata.created_at = core.get("created")
            metadata.modified_at = core.get("modified")

        # Программа создания и версия
        if "docProps/app.xml" in names:
            root = read_xml(archive, "docProps/app.xml")

            metadata.properties["application"] = extract_properties(root)

        # Пользовательские свойства
        if "docProps/custom.xml" in names:
            root = read_xml(archive, "docProps/custom.xml")

            metadata.properties["custom"] = extract_custom_properties(root)

        # Типы содержимого
        if "[Content_Types].xml" in names:
            root = read_xml(archive, "[Content_Types].xml")

            metadata.properties["content_types"] = [
                dict(element.attrib) for element in root
            ]

        # Углублённая структура Excel
        if "xl/workbook.xml" in names:
            metadata.properties["excel"] = extract_excel_structure(archive, names)

        # Наличие цифровых подписей
        metadata.properties["signature_files"] = sorted(
            name
            for name in names
            if name.startswith("_xmlsignatures/") and not name.endswith("/")
        )

        metadata.properties["has_macros"] = any(
            name.lower().endswith("vbaproject.bin") for name in names
        )

        # Внутренняя структура архива
        metadata.internal_files = extract_zip_metadata(archive)

        # Встроенные изображения
        metadata.embedded_images = extract_embedded_images(archive, names)
        metadata.properties["xml_inspection"] = inspect_xml_archive(archive)
    return metadata
