import pytest
from PIL import Image, PngImagePlugin

from app.core.integrity import calculate_sha256
from app.core.models import FileType
from app.parsers.images import parse_image


def create_sample_png(tmp_path):

    path = tmp_path / "sample.png"

    png_metadata = PngImagePlugin.PngInfo()

    png_metadata.add_text("Software", "Test Generator")

    png_metadata.add_text("Comment", "Test metadata")

    Image.new("RGB", (100, 50)).save(path, pnginfo=png_metadata)

    return path


def test_image_type(tmp_path):

    path = create_sample_png(tmp_path)

    result = parse_image(path)

    assert result.file_type == FileType.IMAGE


def test_image_dimensions(tmp_path):

    path = create_sample_png(tmp_path)

    result = parse_image(path)

    assert result.properties["image"]["width"] == 100

    assert result.properties["image"]["height"] == 50


def test_png_software(tmp_path):

    path = create_sample_png(tmp_path)

    result = parse_image(path)

    assert result.properties["metadata"]["Software"] == "Test Generator"


def test_png_comment(tmp_path):

    path = create_sample_png(tmp_path)

    result = parse_image(path)

    assert result.properties["metadata"]["Comment"] == "Test metadata"


def test_image_integrity(tmp_path):

    path = create_sample_png(tmp_path)

    before = calculate_sha256(path)

    parse_image(path)

    assert before == calculate_sha256(path)


@pytest.mark.parametrize(
    "extension, image_format",
    [
        ("png", "PNG"),
        ("jpg", "JPEG"),
        ("webp", "WEBP"),
        ("bmp", "BMP"),
        ("tiff", "TIFF"),
        ("gif", "GIF"),
    ],
)
def test_supported_images(tmp_path, extension, image_format):

    path = tmp_path / f"sample.{extension}"

    Image.new("RGB", (20, 20)).save(path, format=image_format)

    result = parse_image(path)

    assert result.properties["image"]["format"] == image_format
