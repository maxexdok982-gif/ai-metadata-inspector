import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from app.core.models import ScanResult


def export_json(result: ScanResult, output_dir: str | Path = "reports") -> Path:

    directory = Path(output_dir)

    directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")

    unique_id = uuid4().hex[:8]

    filename = f"{result.metadata.filename}_{timestamp}_{unique_id}.json"

    destination = directory / filename

    # Режим x исключает перезапись файлов
    with destination.open("x", encoding="utf-8") as file:
        json.dump(result.to_dict(), file, ensure_ascii=False, indent=2)

    return destination
