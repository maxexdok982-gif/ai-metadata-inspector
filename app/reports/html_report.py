import json
from datetime import UTC, datetime
from html import escape
from pathlib import Path
from uuid import uuid4

from app.core.models import ScanResult


def export_html(result: ScanResult, output_dir: str | Path = "reports") -> Path:

    directory = Path(output_dir)

    directory.mkdir(parents=True, exist_ok=True)

    metadata = result.metadata

    def safe(value):
        return escape(str(value), quote=True)

    if not result.scan_completed:
        conclusion = "Анализ выполнен не полностью"

    elif result.ai_markers_count:
        conclusion = "Обнаружены упоминания ИИ"

    else:
        conclusion = "Известные маркеры ИИ не обнаружены"

    findings_rows = ""

    for finding in result.findings:
        findings_rows += f"""
        <tr>
            <td>{safe(finding.rule_id)}</td>
            <td>{safe(finding.severity.value)}</td>
            <td>
                <b>{safe(finding.title)}</b><br>
                {safe(finding.description)}
            </td>
            <td>{safe(finding.source)}</td>
            <td>{safe(finding.evidence)}</td>
        </tr>
        """

    errors_html = "".join(f"<li>{safe(error)}</li>" for error in result.errors)

    raw_data = safe(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))

    document = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<title>AI Metadata Inspector</title>

<style>
* {{ box-sizing: border-box; }}

body {{
    background: #101318;
    color: #e5e7eb;
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 24px;
}}

main {{
    max-width: 1200px;
    margin: auto;
}}

.card {{
    background: #1b2028;
    border: 1px solid #333b48;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
}}

.metrics {{
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
}}

.metric {{
    padding: 16px;
    background: #252c36;
    border-radius: 8px;
}}

.metric strong {{
    display: block;
    font-size: 28px;
    margin-top: 8px;
}}

.table-wrap {{
    overflow-x: auto;
}}

table {{
    border-collapse: collapse;
    width: 100%;
    min-width: 650px;
}}

td, th {{
    padding: 12px;
    text-align: left;
    border-bottom: 1px solid #39414e;
    overflow-wrap: anywhere;
}}

pre {{
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: 12px;
}}

.muted {{ color: #9ca3af; }}
</style>
</head>

<body>
<main>

<h1>AI Metadata Inspector</h1>
<p class="muted">
Technical Forensic Report · v{safe(result.engine_version)}
</p>

<section class="card">
    <h2>{safe(metadata.filename)}</h2>
    <p>{safe(conclusion)}</p>

    <div class="metrics">

        <div class="metric">
            AI Markers
            <strong>{result.ai_markers_count}</strong>
        </div>

        <div class="metric">
            Findings
            <strong>{result.findings_count}</strong>
        </div>

        <div class="metric">
            Integrity
            <strong>
                {"OK" if result.integrity_verified else "FAIL"}
            </strong>
        </div>

        <div class="metric">
            Scan time
            <strong>{result.scan_duration}s</strong>
        </div>
    
    <div class="metric">
    Software Markers
    <strong>{result.software_markers_count}</strong>
    </div>

    <div class="metric">
    Timestamp Findings
    <strong>{result.timestamp_findings_count}</strong>
    </div>

    <div class="metric">
    Structure Findings
    <strong>{result.structure_findings_count}</strong>
    </div>

    <div class="metric">
    Provenance Findings
    <strong>{result.provenance_findings_count}</strong>
    </div>

    </div>
</section>

<section class="card">

<h2>Сведения о документе</h2>

<p>Формат: {safe(metadata.file_type.value)}</p>
<p>Размер: {metadata.size_bytes} bytes</p>
<p>Создан: {safe(metadata.created_at or "Unknown")}</p>
<p>Изменён: {safe(metadata.modified_at or "Unknown")}</p>

<h3>SHA-256 до анализа</h3>
<pre>{safe(metadata.sha256_before)}</pre>

<h3>SHA-256 после анализа</h3>
<pre>{safe(metadata.sha256_after)}</pre>

</section>

<section class="card">

<h2>Технические находки</h2>

<div class="table-wrap">
<table>
<thead>
<tr>
    <th>ID</th>
    <th>Severity</th>
    <th>Finding</th>
    <th>Source</th>
    <th>Evidence</th>
</tr>
</thead>
<tbody>
{findings_rows}
</tbody>
</table>
</div>

</section>

<section class="card">

<h2>Ошибки и ограничения</h2>
<ul>
{errors_html or "<li>Ошибки не зарегистрированы</li>"}
</ul>

<p class="muted">
Отсутствие известных маркеров не доказывает
отсутствие использования искусственного интеллекта.
Метаданные могут быть неполными или недостоверными.
</p>

</section>

<section class="card">

<details>
<summary>Полные технические данные (JSON)</summary>
<pre>{raw_data}</pre>
</details>

</section>

</main>
</body>
</html>
"""

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")

    unique_id = uuid4().hex[:8]

    destination = directory / (f"{metadata.filename}_{timestamp}_{unique_id}.html")

    with destination.open("x", encoding="utf-8") as file:
        file.write(document)

    return destination
