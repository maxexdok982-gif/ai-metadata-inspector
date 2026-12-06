from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring

from app.core.integrity import calculate_sha256

SUPPORTED_FORMATS = {
    ".docx",
    ".xlsx",
    ".pptx",
}

MAX_XML_SIZE = 16 * 1024 * 1024
MAX_ARCHIVE_SIZE = 256 * 1024 * 1024
MAX_ENTRIES = 10000

PERSONAL_FIELDS = {
    "creator",
    "lastModifiedBy",
}

SOFTWARE_MARKERS = (
    "python",
    "openpyxl",
    "chatgpt",
    "openai",
    "claude",
    "gemini",
    "copilot",
    "libreoffice",
    "reportlab",
    "generated",
)


def local_name(tag):

    return tag.rsplit("}", 1)[-1]


def is_protected_value(value):

    normalized = value.casefold()

    return any(marker in normalized for marker in SOFTWARE_MARKERS)


def validate_archive(archive):

    entries = archive.infolist()

    if len(entries) > MAX_ENTRIES:
        raise ValueError("Too many archive entries")

    if sum(item.file_size for item in entries) > MAX_ARCHIVE_SIZE:
        raise ValueError("Archive size limit exceeded")

    names = archive.namelist()

    if len(names) != len(set(names)):
        raise ValueError("Duplicate archive entries")

    if any(
        "_xmlsignatures/" in name.casefold()
        or "c2pa" in name.casefold()
        or "vbaproject" in name.casefold()
        for name in names
    ):
        raise ValueError(
            "Protected document: signatures, macros or provenance records detected"
        )

    if any(item.flag_bits & 1 for item in entries):
        raise ValueError("Encrypted archive")


def read_core_properties(archive):

    name = "docProps/core.xml"

    if name not in archive.namelist():
        return None

    info = archive.getinfo(name)

    if info.file_size > MAX_XML_SIZE:
        raise ValueError("XML size limit exceeded")

    return fromstring(archive.read(name))


def preview_cleanup(source):

    source = Path(source)

    if source.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported file format")

    changes = []

    with ZipFile(source, "r") as archive:
        validate_archive(archive)

        root = read_core_properties(archive)

        if root is None:
            return changes

        for element in root:
            field = local_name(element.tag)

            value = element.text or ""

            if field not in PERSONAL_FIELDS:
                continue

            if not value.strip():
                continue

            if is_protected_value(value):
                continue

            changes.append(
                {
                    "field": field,
                    "value": value,
                    "source": "docProps/core.xml",
                    "action": "remove",
                }
            )

    return changes


def clean_office_copy(source, destination, selected_fields):

    source = Path(source)
    destination = Path(destination)

    if source.resolve() == destination.resolve():
        raise ValueError("Original file cannot be overwritten")

    if destination.exists():
        raise FileExistsError(destination)

    if source.suffix.lower() != destination.suffix.lower():
        raise ValueError("File extensions must match")

    allowed = set(selected_fields) & PERSONAL_FIELDS

    preview = preview_cleanup(source)

    removable = {item["field"] for item in preview}

    selected = allowed & removable

    if not selected:
        raise ValueError("No eligible personal fields selected")

    original_hash = calculate_sha256(source)

    removed = []
    created = False

    try:
        with ZipFile(source, "r") as original:
            validate_archive(original)

            root = read_core_properties(original)

            for element in list(root):
                field = local_name(element.tag)

                value = element.text or ""

                if (
                    field in selected
                    and value.strip()
                    and not is_protected_value(value)
                ):
                    root.remove(element)

                    removed.append(field)

            if not removed:
                raise ValueError("No eligible fields remain")

            replacement = ET.tostring(
                root,
                encoding="utf-8",
                xml_declaration=True,
            )

            with destination.open("xb") as output:
                created = True

                with ZipFile(output, "w") as cleaned:
                    cleaned.comment = original.comment

                    for entry in original.infolist():
                        content = original.read(entry)

                        if entry.filename == "docProps/core.xml":
                            content = replacement

                        cleaned.writestr(entry, content)

        if calculate_sha256(source) != original_hash:
            raise RuntimeError("Original file changed during processing")

        return {
            "original": str(source),
            "output": str(destination),
            "removed_fields": removed,
            "original_sha256": original_hash,
            "output_sha256": calculate_sha256(destination),
            "original_preserved": True,
        }

    except Exception:
        if created:
            destination.unlink(missing_ok=True)

        raise
