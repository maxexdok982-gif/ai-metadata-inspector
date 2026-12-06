import json
import re
from pathlib import Path

from app.core.models import (
    FileMetadata,
    Finding,
    FindingCategory,
    Severity,
)

SHARED_DIR = Path(__file__).resolve().parents[2] / "shared"


def load_markers(filename: str) -> list[dict]:
    """Загружает базу технических маркеров."""

    path = SHARED_DIR / filename

    with path.open("r", encoding="utf-8-sig") as file:
        data = json.load(file)

    return data["markers"]


def walk_metadata(data, source="metadata"):
    """Рекурсивно обходит вложенные метаданные."""

    if isinstance(data, dict):
        for key, value in data.items():
            # Исключаем повторную обработку
            # основных свойств Office
            if (
                source == "properties.xml_inspection"
                and key == "metadata_fields"
                and isinstance(value, list)
            ):
                for index, record in enumerate(value):
                    if record.get("source") in {
                        "docProps/core.xml",
                        "docProps/app.xml",
                    }:
                        continue

                    yield from walk_metadata(record, f"{source}.{key}[{index}]")

                continue

            # Обычная обработка словаря
            yield from walk_metadata(value, f"{source}.{key}")

    elif isinstance(data, (list, tuple)):
        for index, value in enumerate(data):
            yield from walk_metadata(value, f"{source}[{index}]")

    elif isinstance(data, str):
        yield source, data


def collect_text_sources(metadata: FileMetadata):
    """Собирает текстовые поля для анализа."""

    yield from walk_metadata(metadata.properties, "properties")

    for image in metadata.embedded_images:
        source = image.get("source", "embedded_image")

        yield from walk_metadata(image.get("metadata", {}), f"{source}.metadata")

        yield from walk_metadata(image.get("exif", {}), f"{source}.exif")


def search_markers(
    metadata: FileMetadata,
    markers: list[dict],
    category: FindingCategory,
    severity: Severity,
) -> list[Finding]:

    findings = []
    detected = set()

    for source, value in collect_text_sources(metadata):
        for marker in markers:
            for pattern in marker["patterns"]:
                expression = r"(?<!\w)" + re.escape(pattern) + r"(?!\w)"

                match = re.search(expression, value, flags=re.IGNORECASE)

                if not match:
                    continue

                key = (marker["id"], source)

                if key in detected:
                    break

                detected.add(key)

                start = max(0, match.start() - 60)
                end = min(len(value), match.end() + 60)

                findings.append(
                    Finding(
                        category=category,
                        severity=severity,
                        title=marker["name"],
                        description=(
                            "Обнаружено упоминание "
                            "в технических данных. "
                            "Не подтверждает авторство "
                            "или факт генерации документа."
                        ),
                        source=source,
                        evidence=value[start:end],
                        rule_id=marker["id"],
                    )
                )

                break

    return findings


def analyze_ai_markers(metadata: FileMetadata) -> list[Finding]:

    return search_markers(
        metadata=metadata,
        markers=load_markers("ai_markers.json"),
        category=FindingCategory.AI_MARKER,
        severity=Severity.MEDIUM,
    )
