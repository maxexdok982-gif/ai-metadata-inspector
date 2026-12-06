from collections import Counter

from app.core.models import FileMetadata


def analyze_revision(metadata: FileMetadata) -> dict:
    """Анализ сохранившихся сведений о редактировании."""

    properties = metadata.properties

    core = properties.get("core", {})
    application = properties.get("application", {})

    timestamps = Counter()

    for entry in metadata.internal_files:
        modified = entry.get("modified")

        if modified:
            timestamps[modified] += 1

    dominant = timestamps.most_common(1)[0] if timestamps else None

    unusual_entries = []

    if dominant and len(metadata.internal_files) >= 3:
        dominant_time, count = dominant

        ratio = count / len(metadata.internal_files)

        if ratio >= 0.8:
            unusual_entries = [
                entry["name"]
                for entry in metadata.internal_files
                if entry.get("modified") and entry["modified"] != dominant_time
            ]

    return {
        "created_at": metadata.created_at,
        "modified_at": metadata.modified_at,
        "creator": core.get("creator"),
        "last_modified_by": core.get("lastModifiedBy"),
        "revision": core.get("revision"),
        "editing_time_minutes": application.get("TotalTime"),
        "internal_timestamps": dict(timestamps),
        "dominant_timestamp": (dominant[0] if dominant else None),
        "unusual_internal_entries": unusual_entries,
        "limitations": [
            "Revision fields may originate from templates.",
            "ZIP timestamps are not a complete edit history.",
            "Previous versions cannot be reconstructed.",
        ],
    }
