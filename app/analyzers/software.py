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


def analyze_software(metadata: FileMetadata) -> list[Finding]:

    return search_markers(
        metadata=metadata,
        markers=load_markers("software_markers.json"),
        category=FindingCategory.SOFTWARE,
        severity=Severity.INFO,
    )
