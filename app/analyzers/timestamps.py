import re
from collections import Counter
from datetime import UTC, datetime, timedelta, timezone

from app.core.models import (
    FileMetadata,
    Finding,
    FindingCategory,
    Severity,
)


def parse_timestamp(value: str | None):

    if not isinstance(value, str):
        return None

    value = value.strip()

    # Формат дат PDF
    if value.startswith("D:"):
        match = re.fullmatch(r"D:(\d{14})(Z|[+-]\d{2}'?\d{2}'?)?", value)

        if not match:
            return None

        try:
            result = datetime.strptime(match.group(1), "%Y%m%d%H%M%S")

            zone = match.group(2)

            if zone == "Z":
                return result.replace(tzinfo=UTC)

            if zone:
                offset = zone.replace("'", "")

                sign = 1 if offset[0] == "+" else -1

                delta = timedelta(hours=int(offset[1:3]), minutes=int(offset[3:5]))

                return result.replace(tzinfo=timezone(sign * delta))

            return result

        except ValueError:
            return None

    # EXIF
    try:
        return datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
    except ValueError:
        pass

    # ISO 8601 / Office
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def comparable_dates(first, second):

    if first is None or second is None:
        return False

    return (first.utcoffset() is None) == (second.utcoffset() is None)


def analyze_timestamps(metadata: FileMetadata) -> list[Finding]:

    findings = []

    created = parse_timestamp(metadata.created_at)

    modified = parse_timestamp(metadata.modified_at)

    # Дата изменения раньше даты создания
    if comparable_dates(created, modified) and modified < created:
        findings.append(
            Finding(
                category=FindingCategory.TIMESTAMP,
                severity=Severity.MEDIUM,
                title="Дата изменения раньше создания",
                description=("Обнаружено несоответствие хронологии документа."),
                source="document.timestamps",
                evidence=(f"Created: {created}; Modified: {modified}"),
                rule_id="TS001",
            )
        )

    # Даты из будущего
    now = datetime.now(UTC)

    for name, value in (("created_at", created), ("modified_at", modified)):
        if value is None:
            continue

        # Не сравниваем даты с неизвестной зоной
        if value.utcoffset() is None:
            continue

        if value > now + timedelta(hours=24):
            findings.append(
                Finding(
                    category=FindingCategory.TIMESTAMP,
                    severity=Severity.LOW,
                    title="Дата из будущего",
                    description=(
                        "Возможна ошибка системных часов "
                        "или нестандартное редактирование."
                    ),
                    source=name,
                    evidence=str(value),
                    rule_id="TS002",
                )
            )

    # Распределение временных меток ZIP
    timestamps = Counter(
        item["modified"] for item in metadata.internal_files if item.get("modified")
    )

    total = sum(timestamps.values())

    if total >= 3:
        dominant_date, count = timestamps.most_common(1)[0]

        # Большинство элементов имеют одну дату
        if count / total >= 0.8:
            for item in metadata.internal_files:
                item_date = item.get("modified")

                if not item_date:
                    continue

                if item_date == dominant_date:
                    continue

                findings.append(
                    Finding(
                        category=FindingCategory.TIMESTAMP,
                        severity=Severity.LOW,
                        title="Отличающаяся дата элемента ZIP",
                        description=(
                            "Временная метка отличается "
                            "от большинства элементов "
                            "архива. Возможна пересборка "
                            "или частичное редактирование."
                        ),
                        source=item["name"],
                        evidence=(f"Entry: {item_date}; Dominant: {dominant_date}"),
                        rule_id="TS003",
                    )
                )

    return findings
