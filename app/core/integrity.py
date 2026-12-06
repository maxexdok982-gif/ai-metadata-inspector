import hashlib
import hmac
from pathlib import Path

CHUNK_SIZE = 1024 * 1024


def calculate_sha256(file_path: str | Path) -> str:
    """Вычисляет SHA-256 без изменения файла."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    sha256 = hashlib.sha256()

    with path.open("rb") as file:
        while chunk := file.read(CHUNK_SIZE):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_integrity(hash_before: str, hash_after: str) -> bool:
    """Сравнивает контрольные суммы файла."""

    if not hash_before or not hash_after:
        return False

    return hmac.compare_digest(hash_before, hash_after)
