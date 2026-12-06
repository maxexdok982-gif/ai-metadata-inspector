from pathlib import Path
from time import perf_counter

from app.analyzers.ai_markers import analyze_ai_markers
from app.analyzers.archive import analyze_archive
from app.analyzers.consistency import analyze_consistency
from app.analyzers.provenance import analyze_provenance
from app.analyzers.software import analyze_software
from app.analyzers.structure import analyze_structure
from app.analyzers.timestamps import analyze_timestamps
from app.core.file_detector import detect_file_type
from app.core.integrity import (
    calculate_sha256,
    verify_integrity,
)
from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    ScanResult,
    Severity,
)
from app.parsers.images import parse_image
from app.parsers.office import parse_office
from app.parsers.pdf import parse_pdf

PARSERS = {
    FileType.OFFICE: parse_office,
    FileType.PDF: parse_pdf,
    FileType.IMAGE: parse_image,
}


ANALYZERS = (
    analyze_ai_markers,
    analyze_software,
    analyze_timestamps,
    analyze_structure,
    analyze_archive,
    analyze_consistency,
    analyze_provenance,
)


SUPPORTED_EXTENSIONS = {
    ".xlsx",
    ".xlsm",
    ".xltx",
    ".xltm",
    ".docx",
    ".docm",
    ".pptx",
    ".pptm",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".bmp",
    ".tiff",
    ".tif",
    ".heic",
    ".heif",
    ".heics",
    ".heifs",
}


def deduplicate_findings(findings: list[Finding]) -> list[Finding]:
    """Удаляет идентичные технические находки."""

    unique = []
    seen = set()

    for finding in findings:
        key = (
            finding.category,
            finding.rule_id,
            finding.source,
            finding.evidence,
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(finding)

    return unique


def collect_analysis_errors(metadata: FileMetadata) -> list[str]:
    """Собирает ошибки и ограничения парсеров."""

    errors = []

    properties = metadata.properties

    if properties.get("pdf", {}).get("analysis_limited"):
        errors.append("PDF analysis limited by encryption")

    for key in (
        "xmp_error",
        "exif_error",
        "iptc_error",
        "pdf_structure_error",
    ):
        if properties.get(key):
            errors.append(f"{key}: {properties[key]}")

    inspection = properties.get("xml_inspection", {})

    for item in inspection.get("errors", []):
        errors.append(f"XML {item['source']}: {item['error']}")

    for item in inspection.get("files_skipped", []):
        errors.append(f"Skipped {item['source']}: {item['reason']}")

    if inspection.get("records_truncated"):
        errors.append("XML inspection records truncated")

    provenance = properties.get("provenance", {})

    if provenance.get("scan_limited"):
        errors.append("Provenance scan size limit reached")

    for image in metadata.embedded_images:
        source = image.get("source", "embedded image")

        if image.get("error"):
            errors.append(f"{source}: {image['error']}")

        if image.get("provenance", {}).get("scan_limited"):
            errors.append(f"{source}: provenance scan limited")

    for item in metadata.internal_files:
        if item.get("encrypted"):
            errors.append(f"Encrypted archive entry: {item['name']}")

    return list(dict.fromkeys(errors))


def scan_file(file_path: str | Path) -> ScanResult:
    """Выполняет полный технический анализ файла."""

    started = perf_counter()

    path = Path(file_path)

    metadata = FileMetadata(
        filename=path.name,
        extension=path.suffix.lower(),
        size_bytes=0,
        file_type=FileType.UNKNOWN,
    )

    result = ScanResult(metadata=metadata)

    hash_before = ""

    try:
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        metadata.size_bytes = path.stat().st_size

        # SHA-256 до начала анализа
        hash_before = calculate_sha256(path)
        metadata.sha256_before = hash_before

        # Определение фактического формата
        file_type = detect_file_type(path)

        metadata.file_type = file_type

        parser = PARSERS.get(file_type)

        if parser is None:
            result.errors.append("Unsupported or unknown file format")

        else:
            # Извлечение метаданных
            metadata = parser(path)

            metadata.sha256_before = hash_before

            result.metadata = metadata

            # Запуск всех анализаторов
            for analyzer in ANALYZERS:
                try:
                    findings = analyzer(metadata)
                    result.findings.extend(findings)

                except Exception as error:
                    result.errors.append(f"{analyzer.__name__}: {error}")

            # Сбор ошибок и ограничений парсеров
            result.errors.extend(collect_analysis_errors(metadata))

            for key in ("xmp_error", "exif_error"):
                if metadata.properties.get(key):
                    result.errors.append(f"{key}: {metadata.properties[key]}")

            for image in metadata.embedded_images:
                if image.get("error"):
                    result.errors.append(f"{image.get('source')}: {image['error']}")

    except Exception as error:
        result.errors.append(f"{type(error).__name__}: {error}")

    finally:
        # Проверяем файл даже при ошибке анализа
        if hash_before:
            try:
                hash_after = calculate_sha256(path)

                result.metadata.sha256_before = hash_before

                result.metadata.sha256_after = hash_after

                result.integrity_verified = verify_integrity(hash_before, hash_after)

                if not result.integrity_verified:
                    result.add_finding(
                        Finding(
                            category=FindingCategory.INTEGRITY,
                            severity=Severity.HIGH,
                            title="Нарушение целостности",
                            description=(
                                "Контрольная сумма файла изменилась во время анализа."
                            ),
                            source="SHA-256",
                            evidence=(f"Before: {hash_before}; After: {hash_after}"),
                            rule_id="INT001",
                        )
                    )

                    result.errors.append("File changed during analysis")

            except Exception as error:
                result.errors.append(f"Integrity verification: {error}")
        result.findings = deduplicate_findings(result.findings)

        result.errors = list(dict.fromkeys(result.errors))
        result.scan_duration = round(perf_counter() - started, 4)

        result.scan_completed = not result.errors and result.integrity_verified

    return result


def scan_directory(directory: str | Path, recursive: bool = False) -> list[ScanResult]:
    """Проверяет поддерживаемые файлы в папке."""

    path = Path(directory)

    if not path.is_dir():
        raise NotADirectoryError(path)

    files = path.rglob("*") if recursive else path.iterdir()

    results = []

    for file in sorted(files):
        if not file.is_file():
            continue

        if file.is_symlink():
            continue

        if file.name.startswith("~$"):
            continue

        if file.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        results.append(scan_file(file))

    return results
