from collections import Counter

from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    Severity,
)


def analyze_archive(metadata: FileMetadata) -> list[Finding]:

    if metadata.file_type != FileType.OFFICE:
        return []

    findings = []

    entries = metadata.internal_files

    if not entries:
        return findings

    def add(rule_id, title, description, source, evidence, severity=Severity.LOW):

        findings.append(
            Finding(
                category=FindingCategory.STRUCTURE,
                severity=severity,
                title=title,
                description=description,
                source=source,
                evidence=str(evidence),
                rule_id=rule_id,
            )
        )

    # Версии программ, создавших ZIP
    versions = Counter(
        item["create_version"]
        for item in entries
        if item.get("create_version") is not None
    )

    if len(versions) > 1:
        add(
            "AR001",
            "Различающиеся версии ZIP",
            "Элементы архива имеют разные версии "
            "формата создания. Возможна обработка "
            "различными архиваторами.",
            "archive.create_version",
            dict(versions),
        )

    # Методы сжатия
    methods = Counter(
        item["compression_method"]
        for item in entries
        if item.get("compression_method") is not None
    )

    unusual_methods = {
        method: count for method, count in methods.items() if method not in (0, 8)
    }

    if unusual_methods:
        add(
            "AR002",
            "Нетипичные методы сжатия",
            "Обнаружены методы сжатия, отличные от STORE и DEFLATE.",
            "archive.compression_method",
            unusual_methods,
        )

    # Атрибуты файлов
    attributes = Counter(
        item["external_attr"]
        for item in entries
        if item.get("external_attr") is not None
    )

    if len(entries) >= 5 and attributes:
        dominant, count = attributes.most_common(1)[0]

        if count / len(entries) >= 0.8:
            for item in entries:
                value = item.get("external_attr")

                if value is None or value == dominant:
                    continue

                add(
                    "AR003",
                    "Отличающиеся ZIP-атрибуты",
                    "Атрибуты элемента отличаются от большинства элементов архива.",
                    item["name"],
                    (f"Current: {value}; Dominant: {dominant}"),
                )

    # Дополнительные ZIP-поля
    extra_entries = [
        item["name"] for item in entries if item.get("extra_field_size", 0) > 0
    ]

    if extra_entries:
        add(
            "AR004",
            "Дополнительные поля ZIP",
            "Наличие extra fields может содержать дополнительные технические сведения.",
            "archive.extra_fields",
            extra_entries,
            Severity.INFO,
        )

    # Зашифрованные элементы
    encrypted_entries = [item["name"] for item in entries if item.get("encrypted")]

    if encrypted_entries:
        add(
            "AR005",
            "Зашифрованные элементы архива",
            "Часть внутреннего содержимого может быть недоступна для анализа.",
            "archive.encryption",
            encrypted_entries,
            Severity.MEDIUM,
        )

    # Нетипичные пути внутри архива
    for item in entries:
        name = item["name"]

        normalized = name.replace("\\", "/")

        parts = normalized.split("/")

        if (
            normalized.startswith("/")
            or ".." in parts
            or (len(normalized) >= 2 and normalized[1] == ":")
        ):
            add(
                "AR006",
                "Небезопасный путь внутри ZIP",
                "Обнаружен абсолютный путь или "
                "выход за границы каталога. "
                "Распаковка на диск не выполнялась.",
                name,
                name,
                Severity.HIGH,
            )

    return findings
