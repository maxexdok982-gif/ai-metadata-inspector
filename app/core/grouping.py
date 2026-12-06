def group_findings(findings) -> list:

    groups = {}

    for finding in findings:
        key = (
            finding.category.value,
            finding.rule_id,
            finding.title,
        )

        if key not in groups:
            groups[key] = {
                "category": finding.category.value,
                "rule_id": finding.rule_id,
                "title": finding.title,
                "severity": finding.severity.value,
                "description": finding.description,
                "occurrences": 0,
                "sources": [],
                "evidence": [],
            }

        group = groups[key]

        group["occurrences"] += 1

        if finding.source not in group["sources"]:
            group["sources"].append(finding.source)

        if finding.evidence not in group["evidence"]:
            group["evidence"].append(finding.evidence)

    return list(groups.values())
