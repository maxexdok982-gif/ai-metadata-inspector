from zipfile import ZipFile

from app.core.integrity import calculate_sha256
from app.parsers.office import parse_office
from app.parsers.xml_inspector import (
    inspect_xml_archive,
)


def inspect_sample(tmp_path, content, name="sample.xml"):

    path = tmp_path / "sample.zip"

    with ZipFile(path, "w") as archive:
        archive.writestr(name, content)

    with ZipFile(path, "r") as archive:
        return inspect_xml_archive(archive)


def test_xml_scan(tmp_path):

    result = inspect_sample(tmp_path, "<root><item>Test</item></root>")

    assert result["files_scanned"] == 1


def test_metadata_extraction(tmp_path):

    result = inspect_sample(tmp_path, "<root><generator>ChatGPT</generator></root>")

    fields = result["metadata_fields"]

    assert fields[0]["value"] == "ChatGPT"


def test_namespace_detection(tmp_path):

    result = inspect_sample(tmp_path, '<root xmlns="urn:test"><item/></root>')

    assert "urn:test" in result["namespaces"]


def test_external_relationship(tmp_path):

    result = inspect_sample(
        tmp_path,
        "<Relationships>"
        "<Relationship "
        'Id="rId1" '
        'Target="https://example.com" '
        'TargetMode="External"/>'
        "</Relationships>",
        "sample.rels",
    )

    assert len(result["external_relationships"]) == 1


def test_internal_relationship(tmp_path):

    result = inspect_sample(
        tmp_path,
        '<Relationships><Relationship Target="sheet1.xml"/></Relationships>',
        "sample.rels",
    )

    assert result["external_relationships"] == []


def test_stored_path(tmp_path):

    result = inspect_sample(tmp_path, r'<root path="C:\Users\Test\Desktop"/>')

    assert len(result["stored_paths"]) == 1


def test_xml_profile(tmp_path):

    result = inspect_sample(tmp_path, "<root><item/><item/></root>")

    profile = result["xml_profiles"][0]

    assert profile["element_count"] == 3
    assert profile["unique_tags"] == 2


def test_invalid_xml(tmp_path):

    result = inspect_sample(tmp_path, "<broken>")

    assert len(result["errors"]) == 1


def test_xml_entities_blocked(tmp_path):

    result = inspect_sample(
        tmp_path, '<!DOCTYPE root [<!ENTITY secret "test">]><root>&secret;</root>'
    )

    assert len(result["errors"]) == 1


def test_non_xml_skipped(tmp_path):

    result = inspect_sample(tmp_path, "Test content", "sample.txt")

    assert result["files_scanned"] == 0


def test_office_integration(tmp_path):

    path = tmp_path / "sample.xlsx"

    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")

        archive.writestr("xl/workbook.xml", "<workbook/>")

        archive.writestr("docProps/core.xml", "<root><creator>Test</creator></root>")

    result = parse_office(path)

    inspection = result.properties["xml_inspection"]

    assert inspection["files_scanned"] == 3


def test_read_only(tmp_path):

    path = tmp_path / "sample.zip"

    with ZipFile(path, "w") as archive:
        archive.writestr("sample.xml", "<root/>")

    before = calculate_sha256(path)

    with ZipFile(path, "r") as archive:
        inspect_xml_archive(archive)

    assert calculate_sha256(path) == before


def test_schema_url_is_not_local_path(tmp_path):

    result = inspect_sample(
        tmp_path, '<root uri="http://schemas.microsoft.com/office/word"/>'
    )

    assert result["stored_paths"] == []
