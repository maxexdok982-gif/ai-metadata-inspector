from app.core.models import ScanResult


def analyze_origin(result: ScanResult) -> dict:
    """Сводка технических сведений о происхождении."""

    properties = result.metadata.properties

    application = properties.get("application", {})
    core = properties.get("core", {})
    pdf = properties.get("pdf", {})
    document = properties.get("document", {})

    software = {}
    ai = {}
    provenance = {}

    for finding in result.findings:
        category = finding.category.value

        record = {
            "rule_id": finding.rule_id,
            "name": finding.title,
            "source": finding.source,
            "evidence": finding.evidence,
        }

        if category == "software":
            software.setdefault(finding.rule_id, []).append(record)

        elif category == "ai_marker":
            ai.setdefault(finding.rule_id, []).append(record)

        elif finding.rule_id.startswith("PR"):
            provenance.setdefault(finding.rule_id, []).append(record)

    return {
        "declared_application": (
            application.get("Application")
            or document.get("Producer")
            or pdf.get("Producer")
            or properties.get("Producer")
        ),
        "application_version": application.get("AppVersion"),
        "creator": core.get("creator"),
        "last_modified_by": core.get("lastModifiedBy"),
        "software_candidates": software,
        "ai_references": ai,
        "provenance_references": provenance,
        "unique_software_markers": len(software),
        "unique_ai_markers": len(ai),
        "limitations": [
            "Metadata may be incomplete or modified.",
            "Software references do not prove authorship.",
            "Absence of markers does not exclude AI usage.",
        ],
    }
