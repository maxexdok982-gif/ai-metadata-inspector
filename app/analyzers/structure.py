from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    Severity,
)


def analyze_structure(metadata: FileMetadata) -> list[Finding]:

    findings = []

    props = metadata.properties

    def add(
        rule_id,
        title,
        description,
        source,
        evidence="",
        severity=Severity.INFO,
        category=FindingCategory.STRUCTURE,
    ):

        findings.append(
            Finding(
                category=category,
                severity=severity,
                title=title,
                description=description,
                source=source,
                evidence=str(evidence),
                rule_id=rule_id,
            )
        )

    if metadata.file_type == FileType.OFFICE:
        archive = props.get("archive", {})

        duplicates = archive.get("duplicate_entries", [])

        if duplicates:
            add(
                "ST001",
                "Дубликаты элементов ZIP",
                "Архив содержит повторяющиеся имена.",
                "archive",
                duplicates,
                Severity.MEDIUM,
            )

        if props.get("has_macros"):
            add(
                "ST002",
                "Обнаружены макросы",
                "Макросы не выполнялись.",
                "office.macros",
            )

        excel = props.get("excel", {})

        if excel.get("hidden_sheets"):
            add(
                "ST003",
                "Скрытые листы Excel",
                "Книга содержит скрытые листы.",
                "xl/workbook.xml",
                excel["hidden_sheets"],
            )

        if excel.get("external_links"):
            add(
                "ST004",
                "Внешние ссылки Excel",
                "Обнаружены элементы внешних связей.",
                "xl/externalLinks",
                excel["external_links"],
            )

        if props.get("signature_files"):
            add(
                "ST005",
                "Элементы цифровых подписей",
                "Криптографическая валидность не проверялась.",
                "_xmlsignatures",
                props["signature_files"],
                category=FindingCategory.SIGNATURE,
            )

        if props.get("custom"):
            add(
                "ST006",
                "Пользовательские свойства",
                "Документ содержит дополнительные метаданные.",
                "docProps/custom.xml",
                list(props["custom"]),
            )

        systems = {
            item.get("create_system")
            for item in metadata.internal_files
            if item.get("create_system") is not None
        }

        if len(systems) > 1:
            add(
                "ST007",
                "Разные ZIP host system",
                "Элементы архива имеют разные идентификаторы исходной платформы.",
                "archive.create_system",
                sorted(systems),
                Severity.LOW,
            )

    elif metadata.file_type == FileType.PDF:
        pdf = props.get("pdf", {})

        if pdf.get("encrypted"):
            add(
                "ST008",
                "PDF зашифрован",
                "Доступность метаданных зависит от параметров шифрования.",
                "pdf.encrypted",
            )

        if pdf.get("analysis_limited"):
            add(
                "ST009",
                "Анализ ограничен",
                "Для полного чтения необходим пароль.",
                "pdf.analysis_limited",
                severity=Severity.MEDIUM,
            )

        if pdf.get("has_open_action"):
            add(
                "ST010",
                "PDF OpenAction",
                "Обнаружено действие при открытии. Его содержимое не исполнялось.",
                "pdf.OpenAction",
            )

    elif metadata.file_type == FileType.IMAGE and not props.get("exif"):
        add(
            "ST011",
            "EXIF отсутствует",
            "Отсутствие EXIF является нормальным для многих изображений.",
            "image.exif",
        )

    return findings
