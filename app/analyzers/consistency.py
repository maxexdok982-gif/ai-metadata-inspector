from pathlib import PurePosixPath

from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    Severity,
)

OFFICE_EXTENSIONS = {
    "Excel": {".xlsx", ".xlsm", ".xltx", ".xltm"},
    "Word": {".docx", ".docm", ".dotx", ".dotm"},
    "PowerPoint": {".pptx", ".pptm", ".potx", ".potm", ".ppsx", ".ppsm"},
}


def analyze_consistency(metadata: FileMetadata) -> list[Finding]:

    findings = []

    props = metadata.properties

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

    if metadata.file_type == FileType.OFFICE:
        family = props.get("office_format")

        allowed = OFFICE_EXTENSIONS.get(family, set())

        # Расширение не соответствует содержимому
        if allowed and metadata.extension not in allowed:
            add(
                "CS001",
                "Несоответствие расширения",
                "Расширение файла не соответствует обнаруженному семейству Office.",
                "file.extension",
                (f"Extension: {metadata.extension}; Family: {family}"),
                Severity.MEDIUM,
            )

        names = {item["name"] for item in metadata.internal_files}

        # Проверяем наличие заявленных частей
        for item in props.get("content_types", []):
            part = item.get("PartName")

            if not part:
                continue

            part = part.lstrip("/")

            if part not in names:
                add(
                    "CS002",
                    "Отсутствующая часть документа",
                    "Часть заявлена в Content_Types.xml, но отсутствует внутри архива.",
                    "[Content_Types].xml",
                    part,
                    Severity.MEDIUM,
                )

        # Макросы в формате без поддержки макросов
        if props.get("has_macros") and metadata.extension in {
            ".xlsx",
            ".docx",
            ".pptx",
            ".xltx",
            ".dotx",
            ".potx",
        }:
            add(
                "CS003",
                "Макросы в немакросном формате",
                "Обнаружен VBA-проект в файле с расширением без поддержки макросов.",
                "office.macros",
                metadata.extension,
                Severity.MEDIUM,
            )

        inspection = props.get("xml_inspection", {})

        # Сохранённые пути
        for record in inspection.get("stored_paths", []):
            add(
                "CS004",
                "Сохранённый локальный путь",
                "Документ содержит сведения о файловой системе.",
                record["source"],
                record["value"],
                Severity.INFO,
            )

        # Ошибки XML
        for record in inspection.get("errors", []):
            add(
                "CS005",
                "Ошибка разбора XML",
                "Внутренний XML не удалось полностью обработать.",
                record["source"],
                record["error"],
                Severity.MEDIUM,
            )

        # Внешние связи
        for record in inspection.get("external_relationships", []):
            add(
                "CS006",
                "Внешняя связь Office",
                "Документ ссылается на внешний ресурс. Переход не выполнялся.",
                record["source"],
                record["target"],
                Severity.INFO,
            )

        # Различающиеся XML-профили
        profiles = inspection.get("xml_profiles", [])

        worksheet_profiles = [
            profile
            for profile in profiles
            if (PurePosixPath(profile["source"]).parent.as_posix() == "xl/worksheets")
            and profile["root"] == "worksheet"
        ]

        if len(worksheet_profiles) >= 2:
            declarations = {
                profile["has_xml_declaration"] for profile in worksheet_profiles
            }

            if len(declarations) > 1:
                add(
                    "CS007",
                    "Различия XML-деклараций листов",
                    "Листы Excel имеют неодинаковое "
                    "оформление XML. Это может "
                    "объясняться разными редакторами "
                    "или способами сериализации.",
                    "xl/worksheets",
                    {
                        profile["source"]: profile["has_xml_declaration"]
                        for profile in worksheet_profiles
                    },
                )

    elif metadata.file_type == FileType.PDF:
        if metadata.extension != ".pdf":
            add(
                "CS008",
                "Несоответствие расширения PDF",
                "Содержимое распознано как PDF.",
                "file.extension",
                metadata.extension,
            )

    elif metadata.file_type == FileType.IMAGE:
        image_format = props.get("image", {}).get("format")

        expected_extensions = {
            "PNG": {".png"},
            "JPEG": {".jpg", ".jpeg", ".jpe"},
            "WEBP": {".webp"},
            "GIF": {".gif"},
            "BMP": {".bmp"},
            "TIFF": {".tif", ".tiff"},
        }

        allowed = expected_extensions.get(image_format, set())

        if allowed and metadata.extension not in allowed:
            add(
                "CS009",
                "Несоответствие формата изображения",
                "Расширение не совпадает с фактическим форматом.",
                "image.format",
                (f"Extension: {metadata.extension}; Format: {image_format}"),
            )

    return findings
