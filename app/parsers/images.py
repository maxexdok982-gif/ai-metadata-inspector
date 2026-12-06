from pathlib import Path

from PIL import ExifTags, Image, IptcImagePlugin
from pillow_heif import register_heif_opener

from app.core.models import FileMetadata, FileType

register_heif_opener(thumbnails=False)
from app.parsers.provenance import inspect_provenance


def normalize_value(value):
    """Преобразует метаданные в JSON-совместимый формат."""

    if isinstance(value, bytes):
        if len(value) <= 65536:
            try:
                return value.decode("utf-8")
            except UnicodeDecodeError:
                pass

        return {"type": "binary", "size": len(value)}

    if isinstance(value, dict):
        return {str(key): normalize_value(item) for key, item in value.items()}

    if isinstance(value, (tuple, list)):
        return [normalize_value(item) for item in value]

    if isinstance(value, (str, int, float, bool, type(None))):
        return value

    return str(value)


def parse_image(file_path: str | Path) -> FileMetadata:
    """Читает технические метаданные изображения."""

    path = Path(file_path)

    metadata = FileMetadata(
        filename=path.name,
        extension=path.suffix.lower(),
        size_bytes=path.stat().st_size,
        file_type=FileType.IMAGE,
    )

    with Image.open(path) as image:
        metadata.properties["image"] = {
            "format": image.format,
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
            "animated": getattr(image, "is_animated", False),
            "frames": getattr(image, "n_frames", 1),
        }

        # PNG, JPEG, WEBP и другие свойства
        metadata.properties["metadata"] = normalize_value(image.info)

        # EXIF
        exif = image.getexif()

        exif_data = {}

        for tag_id, value in exif.items():
            tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))

            exif_data[tag_name] = normalize_value(value)

        # Дополнительные EXIF-поля
        try:
            for tag_id, value in exif.get_ifd(34665).items():
                tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))

                exif_data[tag_name] = normalize_value(value)

        except Exception as error:
            metadata.properties["exif_error"] = str(error)

        metadata.properties["exif"] = exif_data

        metadata.created_at = exif_data.get("DateTimeOriginal") or exif_data.get(
            "DateTimeDigitized"
        )

        metadata.modified_at = exif_data.get("DateTime")

        # XMP
        try:
            xmp = image.getxmp()

            if xmp:
                metadata.properties["xmp"] = normalize_value(xmp)

        except Exception as error:
            metadata.properties["xmp_error"] = str(error)

        # IPTC
        try:
            iptc = IptcImagePlugin.getiptcinfo(image)

            if iptc:
                metadata.properties["iptc"] = normalize_value(iptc)

        except Exception as error:
            metadata.properties["iptc_error"] = str(error)

    metadata.properties["provenance"] = inspect_provenance(path)
    return metadata
