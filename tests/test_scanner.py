import json
from zipfile import ZipFile

from PIL import Image, PngImagePlugin

from app.core.integrity import calculate_sha256
from app.core.models import FileType
from app.core.scanner import (
    scan_directory,
    scan_file,
)
from app.reports.html_report import export_html
from app.reports.json_report import export_json


def make_xlsx(tmp_path):

    path = tmp_path / "sample.xlsx"

    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")

        archive.writestr("xl/workbook.xml", "<workbook/>")

        archive.writestr(
            "docProps/core.xml",
            "<properties><creator>Test Author</creator></properties>",
        )

    return path


def test_full_scan(tmp_path):

    path = make_xlsx(tmp_path)

    result = scan_file(path)

    assert result.scan_completed
    assert result.integrity_verified


def test_scan_file_type(tmp_path):

    path = make_xlsx(tmp_path)

    result = scan_file(path)

    assert result.metadata.file_type == FileType.OFFICE


def test_full_integrity(tmp_path):

    path = make_xlsx(tmp_path)

    before = calculate_sha256(path)

    result = scan_file(path)

    assert result.metadata.sha256_before == before
    assert result.metadata.sha256_after == before
    assert before == calculate_sha256(path)


def test_unknown_format(tmp_path):

    path = tmp_path / "sample.txt"

    path.write_text("Unknown format")

    result = scan_file(path)

    assert not result.scan_completed
    assert result.errors


def test_missing_file(tmp_path):

    result = scan_file(tmp_path / "missing.xlsx")

    assert not result.scan_completed
    assert not result.integrity_verified


def test_broken_file(tmp_path):

    path = tmp_path / "broken.pdf"

    path.write_bytes(b"%PDF-1.7\nBroken data")

    result = scan_file(path)

    assert not result.scan_completed
    assert result.integrity_verified


def test_ai_image_scan(tmp_path):

    path = tmp_path / "ai.png"

    info = PngImagePlugin.PngInfo()

    info.add_text("Software", "Midjourney")

    Image.new("RGB", (20, 20)).save(path, pnginfo=info)

    result = scan_file(path)

    assert result.scan_completed
    assert result.ai_markers_count >= 1


def test_directory_scan(tmp_path):

    make_xlsx(tmp_path)

    Image.new("RGB", (20, 20)).save(tmp_path / "image.png")

    results = scan_directory(tmp_path)

    assert len(results) == 2


def test_recursive_scan(tmp_path):

    subdir = tmp_path / "nested"

    subdir.mkdir()

    make_xlsx(subdir)

    assert len(scan_directory(tmp_path, recursive=True)) == 1


def test_json_report(tmp_path):

    path = make_xlsx(tmp_path)

    result = scan_file(path)

    report = export_json(result, tmp_path / "reports")

    assert report.exists()

    data = json.loads(report.read_text(encoding="utf-8"))

    assert data["integrity_verified"] is True


def test_html_report(tmp_path):

    path = make_xlsx(tmp_path)

    result = scan_file(path)

    report = export_html(result, tmp_path / "reports")

    assert report.exists()

    content = report.read_text(encoding="utf-8")

    assert "AI Metadata Inspector" in content


def test_html_escape(tmp_path):

    path = make_xlsx(tmp_path)

    result = scan_file(path)

    result.metadata.properties["test"] = "<script>alert(1)</script>"

    report = export_html(result, tmp_path / "reports")

    content = report.read_text(encoding="utf-8")

    assert "<script>" not in content
    assert "&lt;script&gt;" in content


from app.core.models import (
    FileMetadata,
    Finding,
    FindingCategory,
    ScanResult,
    Severity,
)
from app.core.scanner import (
    collect_analysis_errors,
    deduplicate_findings,
)


def test_engine_version(tmp_path):

    result = scan_file(make_xlsx(tmp_path))

    assert result.engine_version == "0.2.0"


def test_summary_export(tmp_path):

    result = scan_file(make_xlsx(tmp_path))

    data = result.to_dict()

    assert "summary" in data

    assert data["summary"]["status"] == ("completed")


def test_deduplicate_findings():

    finding = Finding(
        category=FindingCategory.STRUCTURE,
        severity=Severity.LOW,
        title="Test",
        description="Test",
        source="sample.xml",
        evidence="Test",
        rule_id="TEST001",
    )

    results = deduplicate_findings([finding, finding, finding])

    assert len(results) == 1


def test_distinct_sources_preserved():

    first = Finding(
        category=FindingCategory.STRUCTURE,
        severity=Severity.LOW,
        title="Test",
        description="Test",
        source="one.xml",
        evidence="Test",
        rule_id="TEST001",
    )

    second = Finding(
        category=FindingCategory.STRUCTURE,
        severity=Severity.LOW,
        title="Test",
        description="Test",
        source="two.xml",
        evidence="Test",
        rule_id="TEST001",
    )

    assert len(deduplicate_findings([first, second])) == 2


def test_partial_xml_scan(tmp_path):

    path = make_xlsx(tmp_path)

    with ZipFile(path, "a") as archive:
        archive.writestr("broken.xml", "<broken>")

    result = scan_file(path)

    assert not result.scan_completed
    assert result.integrity_verified
    assert result.errors
    assert result.analysis_status == "partial"


def test_skipped_xml():

    metadata = FileMetadata(
        filename="sample.xlsx",
        extension=".xlsx",
        size_bytes=100,
        file_type=FileType.OFFICE,
    )

    metadata.properties["xml_inspection"] = {
        "files_skipped": [{"source": "large.xml", "reason": "Size limit"}]
    }

    assert collect_analysis_errors(metadata)


def test_provenance_scan_limit():

    metadata = FileMetadata(
        filename="sample.png",
        extension=".png",
        size_bytes=100,
        file_type=FileType.IMAGE,
    )

    metadata.properties["provenance"] = {"scan_limited": True}

    assert collect_analysis_errors(metadata)


def test_severity_summary(tmp_path):

    result = scan_file(make_xlsx(tmp_path))

    assert sum(result.severity_summary.values()) == result.findings_count


def test_integrity_status():

    metadata = FileMetadata(
        filename="unknown.xlsx",
        extension=".xlsx",
        size_bytes=0,
        file_type=FileType.UNKNOWN,
    )

    result = ScanResult(metadata=metadata)

    assert result.analysis_status == ("integrity_unverified")


def test_html_version(tmp_path):

    result = scan_file(make_xlsx(tmp_path))

    report = export_html(result, tmp_path / "reports")

    assert "v0.2.0" in report.read_text(encoding="utf-8")
