from pathlib import Path

from pypdf import PdfReader

from app.core.models import FileMetadata, FileType
from app.parsers.provenance import inspect_provenance

MAX_XMP_SIZE = 2 * 1024 * 1024


def parse_pdf(file_path: str | Path) -> FileMetadata:
    """Извлекает метаданные PDF без изменения файла."""

    path = Path(file_path)

    metadata = FileMetadata(
        filename=path.name,
        extension=path.suffix.lower(),
        size_bytes=path.stat().st_size,
        file_type=FileType.PDF,
    )

    with path.open("rb") as file:
        reader = PdfReader(file, strict=False)

        metadata.properties["pdf"] = {
            "version": reader.pdf_header,
            "encrypted": reader.is_encrypted,
        }

        if reader.is_encrypted and not reader.decrypt(""):
            metadata.properties["pdf"]["analysis_limited"] = True

            return metadata

        raw_metadata = reader.metadata or {}

        properties = {
            str(key).lstrip("/"): str(value)
            for key, value in raw_metadata.items()
            if value is not None
        }

        metadata.properties["document"] = properties

        metadata.created_at = properties.get("CreationDate")

        metadata.modified_at = properties.get("ModDate")

        metadata.properties["pdf"].update(
            {
                "page_count": len(reader.pages),
                "has_forms": ("/AcroForm" in reader.root_object),
                "has_open_action": ("/OpenAction" in reader.root_object),
                "has_names_tree": ("/Names" in reader.root_object),
            }
        )

        # Извлечение XMP-метаданных
        xmp_object = reader.root_object.get("/Metadata")

        if xmp_object is not None:
            try:
                stream = xmp_object.get_object()
                raw_xmp = stream.get_data()

                if len(raw_xmp) <= MAX_XMP_SIZE:
                    metadata.properties["xmp"] = raw_xmp.decode(
                        "utf-8", errors="replace"
                    )

                else:
                    metadata.properties["xmp_error"] = "XMP size limit exceeded"

            except Exception as error:
                metadata.properties["xmp_error"] = str(error)

        # Дополнительная структура PDF
        root = reader.root_object

        metadata.properties["pdf_structure"] = {
            "has_metadata_stream": ("/Metadata" in root),
            "has_permissions": ("/Perms" in root),
            "has_associated_files": ("/AF" in root),
            "has_collection": ("/Collection" in root),
            "has_piece_info": ("/PieceInfo" in root),
            "has_optional_content": ("/OCProperties" in root),
            "catalog_keys": sorted(str(key) for key in root),
        }

        # Дополнительные поля из дерева Names
        try:
            names = root.get("/Names")

            if names is not None:
                names = names.get_object()

                metadata.properties["pdf_structure"].update(
                    {
                        "has_embedded_files": ("/EmbeddedFiles" in names),
                        "has_javascript": ("/JavaScript" in names),
                    }
                )

        except Exception as error:
            metadata.properties["pdf_structure_error"] = str(error)

    metadata.properties["provenance"] = inspect_provenance(path)
    return metadata
