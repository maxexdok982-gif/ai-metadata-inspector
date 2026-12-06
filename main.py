import argparse
from pathlib import Path

from app.core.scanner import (
    scan_directory,
    scan_file,
)
from app.reports.console_report import print_report
from app.reports.html_report import export_html
from app.reports.json_report import export_json

VERSION = "0.2.0"


def main():

    parser = argparse.ArgumentParser(
        prog="AI Metadata Inspector",
        description=("Read-only forensic metadata analysis"),
    )

    parser.add_argument("path", help="File or directory to analyze")

    parser.add_argument("--recursive", action="store_true", help="Scan subdirectories")

    parser.add_argument(
        "--report", choices=["console", "json", "html", "all"], default="console"
    )

    parser.add_argument("--output", default="reports", help="Report output directory")

    parser.add_argument("--version", action="version", version=VERSION)

    args = parser.parse_args()

    path = Path(args.path)

    if not path.exists():
        parser.error(f"Path not found: {path}")

    if path.is_dir():
        results = scan_directory(path, recursive=args.recursive)

    else:
        results = [scan_file(path)]

    if not results:
        print("No supported files found.")

        return 1

    for result in results:
        print_report(result)

        if args.report in ("json", "all"):
            destination = export_json(result, args.output)

            print(f"JSON: {destination}")

        if args.report in ("html", "all"):
            destination = export_html(result, args.output)

            print(f"HTML: {destination}")

    print(f"\nScanned files: {len(results)}")

    successful = sum(result.scan_completed for result in results)

    print(f"Completed: {successful}")

    return 0 if successful == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
