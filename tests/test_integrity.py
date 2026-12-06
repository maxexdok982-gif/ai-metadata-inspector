import hashlib

from app.core.integrity import (
    calculate_sha256,
    verify_integrity,
)


def test_sha256(tmp_path):
    file = tmp_path / "sample.txt"
    content = b"AI Metadata Inspector"

    file.write_bytes(content)

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_sha256(file) == expected


def test_integrity_unchanged(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("Original content")

    before = calculate_sha256(file)
    after = calculate_sha256(file)

    assert verify_integrity(before, after)


def test_integrity_changed(tmp_path):
    file = tmp_path / "sample.txt"
    file.write_text("Original content")

    before = calculate_sha256(file)

    file.write_text("Modified content")

    after = calculate_sha256(file)

    assert not verify_integrity(before, after)


def test_empty_hashes():
    assert not verify_integrity("", "")
