from pathlib import Path

from app.core.scanner import scan_file

MISSING = object()


def compare_values(left, right, path=""):

    changes = []

    if isinstance(left, dict) and isinstance(right, dict):
        keys = sorted(set(left) | set(right))

        for key in keys:
            child_path = f"{path}.{key}" if path else key

            changes.extend(
                compare_values(
                    left.get(key, MISSING),
                    right.get(key, MISSING),
                    child_path,
                )
            )

    elif left is MISSING:
        changes.append(
            {
                "path": path,
                "type": "added",
                "before": None,
                "after": right,
            }
        )

    elif right is MISSING:
        changes.append(
            {
                "path": path,
                "type": "removed",
                "before": left,
                "after": None,
            }
        )

    elif left != right:
        changes.append(
            {
                "path": path,
                "type": "modified",
                "before": left,
                "after": right,
            }
        )

    return changes


def compare_results(first, second):

    left = first.metadata
    right = second.metadata

    left_entries = {entry["name"]: entry for entry in left.internal_files}

    right_entries = {entry["name"]: entry for entry in right.internal_files}

    left_names = set(left_entries)
    right_names = set(right_entries)

    modified = []

    for name in sorted(left_names & right_names):
        if left_entries[name].get("crc32") != right_entries[name].get(
            "crc32"
        ) or left_entries[name].get("size") != right_entries[name].get("size"):
            modified.append(name)

    metadata_changes = compare_values(left.properties, right.properties, "properties")

    return {
        "first_file": left.filename,
        "second_file": right.filename,
        "comparison_complete": (first.scan_completed and second.scan_completed),
        "identical": (
            left.sha256_before == right.sha256_before
            if left.sha256_before and right.sha256_before
            else None
        ),
        "size_difference": (right.size_bytes - left.size_bytes),
        "metadata_changes": metadata_changes,
        "internal_files": {
            "added": sorted(right_names - left_names),
            "removed": sorted(left_names - right_names),
            "modified": modified,
        },
        "ai_markers": {
            "before": first.ai_markers_count,
            "after": second.ai_markers_count,
        },
        "software_markers": {
            "before": first.software_markers_count,
            "after": second.software_markers_count,
        },
        "integrity_verified": (first.integrity_verified and second.integrity_verified),
    }


def compare_files(first_path, second_path):

    first = scan_file(Path(first_path))
    second = scan_file(Path(second_path))

    return compare_results(first, second)
