from pathlib import Path

MAX_SCAN_SIZE = 64 * 1024 * 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

C2PA_UUID = bytes.fromhex("6332706100110010800000AA00389B71")


def inspect_png_chunks(data: bytes) -> list[dict]:
    """Ищет контейнеры происхождения в PNG."""

    if not data.startswith(PNG_SIGNATURE):
        return []

    findings = []
    offset = 8

    while offset + 12 <= len(data):
        length = int.from_bytes(data[offset : offset + 4], "big")

        chunk_type = data[offset + 4 : offset + 8]

        end = offset + 12 + length

        if end > len(data):
            break

        if chunk_type == b"caBX":
            findings.append(
                {
                    "type": "PNG caBX",
                    "offset": offset,
                    "size": length,
                    "verified": False,
                }
            )

        if chunk_type == b"IEND":
            break

        offset = end

    return findings


def inspect_jpeg_segments(data: bytes) -> list[dict]:
    """Ищет JUMBF-кандидаты в JPEG APP11."""

    if not data.startswith(b"\xff\xd8"):
        return []

    findings = []
    offset = 2

    while offset + 4 <= len(data):
        if data[offset] != 0xFF:
            break

        while offset < len(data) and data[offset] == 0xFF:
            offset += 1

        if offset >= len(data):
            break

        marker = data[offset]
        offset += 1

        # Конец заголовочной области
        if marker in (0xDA, 0xD9):
            break

        # Маркеры без длины
        if marker in (0x01, 0xD0, 0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7):
            continue

        if offset + 2 > len(data):
            break

        length = int.from_bytes(data[offset : offset + 2], "big")

        if length < 2:
            break

        end = offset + length

        if end > len(data):
            break

        payload = data[offset + 2 : end]

        if (
            marker == 0xEB
            and payload.startswith(b"JP")
            and (b"jumb" in payload or C2PA_UUID in payload)
        ):
            findings.append(
                {
                    "type": "JPEG APP11 JUMBF",
                    "offset": offset - 2,
                    "size": length,
                    "verified": False,
                }
            )

        offset = end

    return findings


def inspect_provenance_bytes(data: bytes) -> dict:
    """Ищет неподтверждённые маркеры происхождения."""

    lower_data = data.lower()

    containers = inspect_png_chunks(data) + inspect_jpeg_segments(data)

    markers = []

    binary_patterns = {
        "C2PA UUID": C2PA_UUID,
    }

    for name, pattern in binary_patterns.items():
        position = data.find(pattern)

        if position >= 0:
            markers.append(
                {
                    "name": name,
                    "offset": position,
                }
            )

    text_patterns = {
        "C2PA Claim": b"c2pa.claim",
        "C2PA Manifest": b"c2pa.manifest",
        "C2PA Actions": b"c2pa.actions",
        "Content Credentials": b"content credentials",
        "JUMBF URI": b"self#jumbf",
    }

    for name, pattern in text_patterns.items():
        position = lower_data.find(pattern)

        if position >= 0:
            markers.append(
                {
                    "name": name,
                    "offset": position,
                }
            )

    return {
        "containers": containers,
        "markers": markers,
        "candidate_detected": bool(containers or markers),
        "cryptographically_verified": False,
        "bytes_scanned": len(data),
    }


def inspect_provenance(file_path: str | Path) -> dict:
    """Открывает исходный файл только для чтения."""

    path = Path(file_path)

    size = path.stat().st_size

    with path.open("rb") as file:
        data = file.read(MAX_SCAN_SIZE)

    result = inspect_provenance_bytes(data)

    result["scan_limited"] = size > MAX_SCAN_SIZE

    return result
