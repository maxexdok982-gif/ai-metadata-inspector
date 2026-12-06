import pytest
from PIL import Image
from pillow_heif import register_heif_opener

from app.core.models import FileType
from app.core.scanner import scan_file

register_heif_opener()


@pytest.fixture
def heif_file(tmp_path):

    path = tmp_path / "sample.heic"

    Image.new("RGB", (64, 64), "blue").save(path, format="HEIF")

    return path


def test_heif_scan(heif_file):

    result = scan_file(heif_file)

    assert result.scan_completed, result.errors

    assert result.metadata.file_type == FileType.IMAGE


def test_heif_integrity(heif_file):

    result = scan_file(heif_file)

    assert result.integrity_verified

    assert result.metadata.sha256_before == (result.metadata.sha256_after)


def test_heif_dimensions(heif_file):

    with Image.open(heif_file) as image:
        assert image.size == (64, 64)
