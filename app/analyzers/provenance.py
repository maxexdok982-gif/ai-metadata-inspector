from app.analyzers.ai_markers import (
    load_markers,
    search_markers,
)
from app.core.models import (
    FileMetadata,
    Finding,
    FindingCategory,
    Severity,
)


def analyze_provenance(metadata: FileMetadata) -> list[Finding]:

    findings = search_markers(
        metadata=metadata,
        markers=load_markers("provenance_markers.json"),
        category=FindingCategory.STRUCTURE,
        severity=Severity.INFO,
    )

    sources = [(metadata.filename, metadata.properties.get("provenance", {}))]

    for image in metadata.embedded_images:
        sources.append((image.get("source", "image"), image.get("provenance", {})))

    for source, provenance in sources:
        for container in provenance.get("containers", []):
            findings.append(
                Finding(
                    category=FindingCategory.STRUCTURE,
                    severity=Severity.INFO,
                    title="Контейнер происхождения",
                    description=(
                        "Обнаружена потенциальная "
                        "структура Content Credentials. "
                        "Подпись и манифест "
                        "не верифицированы."
                    ),
                    source=source,
                    evidence=str(container),
                    rule_id="PR008",
                )
            )

        for marker in provenance.get("markers", []):
            findings.append(
                Finding(
                    category=FindingCategory.STRUCTURE,
                    severity=Severity.INFO,
                    title="Бинарный маркер происхождения",
                    description=(
                        "Обнаружено совпадение "
                        "с известным техническим маркером. "
                        "Подлинность не установлена."
                    ),
                    source=source,
                    evidence=str(marker),
                    rule_id="PR009",
                )
            )

        if provenance.get("scan_limited"):
            findings.append(
                Finding(
                    category=FindingCategory.STRUCTURE,
                    severity=Severity.LOW,
                    title="Анализ происхождения ограничен",
                    description=("Проверена только начальная часть файла."),
                    source=source,
                    evidence=str(provenance.get("bytes_scanned", 0)),
                    rule_id="PR010",
                )
            )

    return findings
