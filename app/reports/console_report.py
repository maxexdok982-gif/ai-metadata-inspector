from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from app.core.models import (
    ScanResult,
    Severity,
)

console = Console()


SEVERITY_COLORS = {
    Severity.INFO: "cyan",
    Severity.LOW: "yellow",
    Severity.MEDIUM: "dark_orange",
    Severity.HIGH: "red",
}


def print_report(result: ScanResult) -> None:

    metadata = result.metadata

    console.print(
        Panel(
            "AI Metadata Inspector v0.1.0",
            title="Forensic Analysis",
            border_style="blue",
        )
    )

    table = Table(title="Основные сведения")

    table.add_column("Параметр")
    table.add_column("Значение")

    table.add_row("Файл", Text(metadata.filename))
    table.add_row("Формат", metadata.file_type.value)

    table.add_row("Размер", f"{metadata.size_bytes:,} bytes")

    table.add_row("Дата создания", Text(metadata.created_at or "Не указана"))

    table.add_row("Дата изменения", Text(metadata.modified_at or "Не указана"))

    table.add_row("Маркеры ИИ", str(result.ai_markers_count))

    table.add_row("Всего находок", str(result.findings_count))

    table.add_row(
        "Целостность",
        "[green]Подтверждена[/green]"
        if result.integrity_verified
        else "[red]Не подтверждена[/red]",
    )

    table.add_row(
        "Статус анализа",
        "[green]Завершён[/green]"
        if result.scan_completed
        else "[yellow]Неполный[/yellow]",
    )

    table.add_row("Время анализа", f"{result.scan_duration} sec")

    table.add_row("Маркеры стороннего ПО", str(result.software_markers_count))

    table.add_row("Аномалии временных меток", str(result.timestamp_findings_count))

    table.add_row("Структурные находки", str(result.structure_findings_count))

    table.add_row("Маркеры происхождения", str(result.provenance_findings_count))

    console.print(table)

    if result.findings:
        findings_table = Table(title="Технические находки")

        findings_table.add_column("ID")
        findings_table.add_column("Уровень")
        findings_table.add_column("Находка")
        findings_table.add_column("Источник")
        findings_table.add_column("Данные")

        for finding in result.findings:
            color = SEVERITY_COLORS.get(finding.severity, "white")

            findings_table.add_row(
                Text(finding.rule_id),
                Text(finding.severity.value, style=color),
                Text(finding.title),
                Text(finding.source),
                Text(finding.evidence),
            )

        console.print(findings_table)

    console.print("\n[bold]SHA-256[/bold]")

    console.print(Text(metadata.sha256_before or "Недоступен"))

    if result.errors:
        console.print("\n[red]Ошибки и ограничения[/red]")

        for error in result.errors:
            console.print(Text(f"- {error}"))

    if not result.scan_completed:
        conclusion = "Анализ выполнен не полностью. Однозначное заключение невозможно."

    elif result.ai_markers_count:
        conclusion = (
            "Обнаружены упоминания инструментов ИИ. Требуется дополнительная проверка."
        )

    else:
        conclusion = (
            "Известные маркеры ИИ в исследованных "
            "метаданных не обнаружены. "
            "Это не доказывает отсутствие ИИ."
        )

    console.print(Panel(conclusion, title="Заключение", border_style="blue"))
