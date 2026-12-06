from app.core.grouping import group_findings
from app.core.models import (
    Finding,
    FindingCategory,
    Severity,
)


def make_finding(source="test"):

    return Finding(
        category=FindingCategory.SOFTWARE,
        severity=Severity.INFO,
        title="Python",
        description="Software reference",
        source=source,
        evidence="Python",
        rule_id="SW015",
    )


def test_empty_group():

    assert group_findings([]) == []


def test_single_group():

    groups = group_findings([make_finding()])

    assert len(groups) == 1
    assert groups[0]["occurrences"] == 1


def test_duplicate_group():

    groups = group_findings([make_finding("first"), make_finding("second")])

    assert len(groups) == 1
    assert groups[0]["occurrences"] == 2


def test_sources_preserved():

    groups = group_findings([make_finding("first"), make_finding("second")])

    assert groups[0]["sources"] == ["first", "second"]


def test_evidence_deduplicated():

    groups = group_findings([make_finding(), make_finding()])

    assert groups[0]["evidence"] == ["Python"]
