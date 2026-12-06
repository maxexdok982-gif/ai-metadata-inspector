import re
from collections import Counter
from zipfile import ZipFile

from defusedxml import ElementTree as ET

MAX_XML_SIZE = 16 * 1024 * 1024
MAX_TOTAL_XML_SIZE = 64 * 1024 * 1024
MAX_RECORDS = 5000
MAX_VALUE_LENGTH = 4096


METADATA_TAGS = {
    "creator",
    "lastmodifiedby",
    "author",
    "application",
    "appversion",
    "generator",
    "producer",
    "software",
    "company",
    "manager",
    "description",
    "keywords",
    "abspath",
    "fileversion",
    "user",
    "username",
    "lastprinted",
    "created",
    "modified",
}


PATH_PATTERN = re.compile(
    r"(?i)^(?:[a-z]:[\\/]|\\\\|/Users/|/home/|/var/|/tmp/|file://)"
)


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def is_xml_part(name: str) -> bool:
    return name.lower().endswith((".xml", ".rels", ".vml"))


def inspect_xml_archive(archive: ZipFile) -> dict:
    """Исследует XML без распаковки файлов на диск."""

    result = {
        "files_scanned": 0,
        "files_skipped": [],
        "errors": [],
        "namespaces": [],
        "metadata_fields": [],
        "external_relationships": [],
        "stored_paths": [],
        "xml_profiles": [],
        "records_truncated": False,
    }

    namespaces = set()
    total_size = 0

    def append_record(key, record):

        if len(result[key]) >= MAX_RECORDS:
            result["records_truncated"] = True
            return

        result[key].append(record)

    for info in archive.infolist():
        name = info.filename

        if info.is_dir() or not is_xml_part(name):
            continue

        if info.file_size > MAX_XML_SIZE:
            result["files_skipped"].append(
                {
                    "source": name,
                    "reason": "XML size limit",
                }
            )

            continue

        if total_size + info.file_size > MAX_TOTAL_XML_SIZE:
            result["files_skipped"].append(
                {
                    "source": name,
                    "reason": "Total XML size limit",
                }
            )

            continue

        try:
            raw_xml = archive.read(info)

            total_size += len(raw_xml)

            root = ET.fromstring(raw_xml)

        except Exception as error:
            result["errors"].append(
                {
                    "source": name,
                    "error": str(error),
                }
            )

            continue

        result["files_scanned"] += 1

        tags = Counter()

        for element in root.iter():
            if not isinstance(element.tag, str):
                continue

            tag = local_name(element.tag)

            tags[tag] += 1

            if element.tag.startswith("{"):
                namespace = element.tag.split("}", 1)[0][1:]

                namespaces.add(namespace)

            # Известные технические поля
            if tag.lower() in METADATA_TAGS:
                value = (element.text or "").strip()

                if value:
                    append_record(
                        "metadata_fields",
                        {
                            "source": name,
                            "field": tag,
                            "value": value[:MAX_VALUE_LENGTH],
                        },
                    )

            for attribute, value in element.attrib.items():
                attr_name = local_name(attribute)

                if attr_name.lower() in METADATA_TAGS:
                    append_record(
                        "metadata_fields",
                        {
                            "source": name,
                            "field": f"{tag}@{attr_name}",
                            "value": value[:MAX_VALUE_LENGTH],
                        },
                    )

                # Сохранённые локальные пути
                if PATH_PATTERN.search(value):
                    append_record(
                        "stored_paths",
                        {
                            "source": name,
                            "field": f"{tag}@{attr_name}",
                            "value": value[:MAX_VALUE_LENGTH],
                        },
                    )

                # External Office relationships
            if (
                tag == "Relationship"
                and element.attrib.get("TargetMode", "").lower() == "external"
            ):
                append_record(
                    "external_relationships",
                    {
                        "source": name,
                        "target": element.attrib.get("Target", "")[:MAX_VALUE_LENGTH],
                        "type": element.attrib.get("Type", ""),
                        "id": element.attrib.get("Id", ""),
                    },
                )

        append_record(
            "xml_profiles",
            {
                "source": name,
                "root": local_name(root.tag),
                "element_count": sum(tags.values()),
                "unique_tags": len(tags),
                "has_xml_declaration": (raw_xml.lstrip().startswith(b"<?xml")),
                "has_utf8_bom": (raw_xml.startswith(b"\xef\xbb\xbf")),
            },
        )

    result["namespaces"] = sorted(namespaces)

    return result
