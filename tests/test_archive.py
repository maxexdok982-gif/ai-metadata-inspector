from app.analyzers.archive import analyze_archive
from app.core.models import FileMetadata, FileType


def make_metadata():
    return FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=100,
        file_type=FileType.OFFICE,
    )


def make_entry(name, **kwargs):

    entry = {
        "name": name,
        "create_version": 20,
        "compression_method": 8,
        "external_attr": 100,
        "extra_field_size": 0,
        "encrypted": False,
    }

    entry.update(kwargs)

    return entry


def test_clean_archive():

    metadata = make_metadata()

    metadata.internal_files = [make_entry(f"file{i}.xml") for i in range(10)]

    assert analyze_archive(metadata) == []


def test_mixed_versions():

    metadata = make_metadata()

    metadata.internal_files = [
        make_entry("one.xml"),
        make_entry("two.xml", create_version=30),
    ]

    findings = analyze_archive(metadata)

    assert any(item.rule_id == "AR001" for item in findings)


def test_unusual_compression():

    metadata = make_metadata()

    metadata.internal_files = [make_entry("one.xml", compression_method=12)]

    assert any(item.rule_id == "AR002" for item in analyze_archive(metadata))


def test_different_attributes():

    metadata = make_metadata()

    metadata.internal_files = [make_entry(f"file{i}.xml") for i in range(10)]

    metadata.internal_files.append(make_entry("different.xml", external_attr=200))

    assert any(item.rule_id == "AR003" for item in analyze_archive(metadata))


def test_extra_fields():

    metadata = make_metadata()

    metadata.internal_files = [make_entry("file.xml", extra_field_size=24)]

    assert any(item.rule_id == "AR004" for item in analyze_archive(metadata))


def test_encrypted_entry():

    metadata = make_metadata()

    metadata.internal_files = [make_entry("file.xml", encrypted=True)]

    assert any(item.rule_id == "AR005" for item in analyze_archive(metadata))


def test_unsafe_path():

    metadata = make_metadata()

    metadata.internal_files = [make_entry("../unsafe.xml")]

    assert any(item.rule_id == "AR006" for item in analyze_archive(metadata))


def test_absolute_path():

    metadata = make_metadata()

    metadata.internal_files = [make_entry("C:/unsafe.xml")]

    assert any(item.rule_id == "AR006" for item in analyze_archive(metadata))


def test_empty_archive():

    assert analyze_archive(make_metadata()) == []


def test_ignore_pdf():

    metadata = make_metadata()

    metadata.file_type = FileType.PDF

    assert analyze_archive(metadata) == []
