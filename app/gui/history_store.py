import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from app.core.models import (
    FileMetadata,
    FileType,
    Finding,
    FindingCategory,
    ScanResult,
    Severity,
)


def restore_result(data: dict) -> ScanResult:
    """Восстанавливает ScanResult из JSON."""

    metadata = dict(data["metadata"])

    metadata["file_type"] = FileType(metadata["file_type"])

    result = ScanResult(metadata=FileMetadata(**metadata))

    for item in data.get("findings", []):
        values = dict(item)

        values["category"] = FindingCategory(values["category"])

        values["severity"] = Severity(values["severity"])

        result.findings.append(Finding(**values))

    result.errors = data.get("errors", [])

    result.integrity_verified = data.get("integrity_verified", False)

    result.scan_completed = data.get("scan_completed", False)

    result.scan_duration = data.get("scan_duration", 0.0)

    result.engine_version = data.get("engine_version", "unknown")

    return result


class HistoryStore:
    def __init__(self, path):

        self.path = Path(path)

    def connect(self):

        connection = sqlite3.connect(self.path, timeout=10)

        connection.row_factory = sqlite3.Row

        connection.execute("PRAGMA secure_delete = ON")

        return connection

    def save(self, result: ScanResult) -> int:

        self.path.parent.mkdir(parents=True, exist_ok=True)

        with closing(self.connect()) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY,
                    scanned_at TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    status TEXT NOT NULL,
                    ai_markers INTEGER NOT NULL,
                    findings INTEGER NOT NULL,
                    payload TEXT NOT NULL
                )
            """)

            cursor = connection.execute(
                """
                INSERT INTO scans (
                    scanned_at,
                    filename,
                    status,
                    ai_markers,
                    findings,
                    payload
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    datetime.now(UTC).isoformat(),
                    result.metadata.filename,
                    result.analysis_status,
                    result.ai_markers_count,
                    result.findings_count,
                    json.dumps(result.to_dict(), ensure_ascii=False),
                ),
            )

            connection.commit()

            return int(cursor.lastrowid)

    def list_results(self, limit=500):

        if not self.path.exists():
            return []

        with closing(self.connect()) as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    scanned_at,
                    filename,
                    status,
                    ai_markers,
                    findings
                FROM scans
                ORDER BY id DESC
                LIMIT ?
            """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]

    def load(self, scan_id):

        if not self.path.exists():
            return None

        with closing(self.connect()) as connection:
            row = connection.execute(
                """
                SELECT payload
                FROM scans
                WHERE id = ?
            """,
                (scan_id,),
            ).fetchone()

            if row is None:
                return None

            return restore_result(json.loads(row["payload"]))

    def clear(self):

        if not self.path.exists():
            return

        with closing(self.connect()) as connection:
            connection.execute("DELETE FROM scans")

            connection.commit()

            connection.execute("VACUUM")
