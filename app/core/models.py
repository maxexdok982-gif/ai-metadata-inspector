from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class FileType(str, Enum):
    OFFICE = "office"
    PDF = "pdf"
    IMAGE = "image"
    UNKNOWN = "unknown"


class Severity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FindingCategory(str, Enum):
    AI_MARKER = "ai_marker"
    SOFTWARE = "software"
    TIMESTAMP = "timestamp"
    STRUCTURE = "structure"
    INTEGRITY = "integrity"
    SIGNATURE = "signature"


@dataclass
class Finding:
    """Отдельный обнаруженный технический признак."""

    category: FindingCategory
    severity: Severity
    title: str
    description: str
    source: str
    evidence: str = ""
    rule_id: str = ""


@dataclass
class FileMetadata:
    """Метаданные исследуемого файла."""

    filename: str
    extension: str
    size_bytes: int
    file_type: FileType

    sha256_before: str = ""
    sha256_after: str = ""

    created_at: str | None = None
    modified_at: str | None = None

    properties: dict[str, Any] = field(default_factory=dict)
    internal_files: list[dict[str, Any]] = field(default_factory=list)
    embedded_images: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ScanResult:
    """Итоговый результат технической проверки."""

    metadata: FileMetadata

    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    integrity_verified: bool = False
    scan_completed: bool = False
    scan_duration: float = 0.0
    engine_version: str = "0.2.0"

    def add_finding(self, finding: Finding) -> None:
        self.findings.append(finding)

    def to_dict(self) -> dict:

        data = asdict(self)

        data["summary"] = {
            "status": self.analysis_status,
            "total_findings": self.findings_count,
            "ai_markers": self.ai_markers_count,
            "software_markers": self.software_markers_count,
            "timestamp_findings": self.timestamp_findings_count,
            "structure_findings": self.structure_findings_count,
            "provenance_findings": self.provenance_findings_count,
            "severity": self.severity_summary,
        }

        return data

    @property
    def ai_markers_count(self) -> int:
        return sum(
            finding.category == FindingCategory.AI_MARKER for finding in self.findings
        )

    @property
    def findings_count(self) -> int:
        return len(self.findings)

    @property
    def software_markers_count(self) -> int:

        return sum(
            finding.category == FindingCategory.SOFTWARE for finding in self.findings
        )

    @property
    def timestamp_findings_count(self) -> int:

        return sum(
            finding.category == FindingCategory.TIMESTAMP for finding in self.findings
        )

    @property
    def structure_findings_count(self) -> int:

        return sum(
            finding.category == FindingCategory.STRUCTURE for finding in self.findings
        )

    @property
    def provenance_findings_count(self) -> int:

        return sum(finding.rule_id.startswith("PR") for finding in self.findings)

    @property
    def severity_summary(self) -> dict:

        return {
            severity.value: sum(
                finding.severity == severity for finding in self.findings
            )
            for severity in Severity
        }

    @property
    def analysis_status(self) -> str:

        if not self.integrity_verified:
            return "integrity_unverified"

        if not self.scan_completed:
            return "partial"

        return "completed"
