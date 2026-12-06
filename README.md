
# AI Metadata Inspector

![Version](https://img.shields.io/badge/version-0.3.2-blue)
![Python](https://img.shields.io/badge/Python-3.15-blue)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![Tests](https://img.shields.io/badge/tests-210%20passed-brightgreen)
![Status](https://img.shields.io/badge/status-alpha-orange)

A privacy-focused, offline metadata inspection and digital
forensic analysis toolkit for documents and images.

AI Metadata Inspector helps users investigate file metadata,
software references, AI-related indicators, document structure,
timestamps, and potential provenance information.

All analysis is performed locally.

## Features

### Metadata Analysis

- Microsoft Office metadata extraction
- PDF document inspection
- Image metadata extraction
- EXIF, XMP and IPTC analysis
- Embedded image inspection
- Raw metadata visualization

### Technical and Forensic Analysis

- Known AI-related metadata markers
- Software identification markers
- Timestamp consistency checks
- ZIP archive structure analysis
- Hidden worksheets detection
- Macro detection
- External relationship detection
- File format consistency checks
- Digital signature indicators
- C2PA and Content Credentials indicators

### Privacy and Integrity

- Offline processing
- Read-only inspection of source files
- SHA-256 integrity verification
- Optional local scan history
- No external AI API required
- No mandatory cloud services

### Metadata Cleaning

- Preview eligible personal metadata
- User-controlled field selection
- Office and PDF support
- Separate output copies
- Original file overwrite protection
- Post-processing integrity checks

### Reporting

- Interactive desktop results
- Finding severity levels
- Search and filtering
- Raw JSON metadata
- JSON report export
- HTML report export

## Supported Formats

| Format | Inspection |
|--------|------------|
| DOCX / DOCM | Supported |
| XLSX / XLSM | Supported |
| PPTX / PPTM | Supported |
| PDF | Supported |
| JPEG | Supported |
| PNG | Supported |
| TIFF | Supported |
| GIF | Supported |
| BMP | Supported |
| WEBP | Supported |
| HEIC / HEIF | Supported |

Metadata cleaning is currently limited to eligible Office
and PDF documents.

## Architecture

    Input File
        |
        v
    File Detection
        |
        v
    Metadata Parsers
        |
        v
    Analysis Engine
        |
        v
    Integrity Verification
        |
        v
    Results / Reports

The analysis engine is independent of the desktop interface.

## Project Structure

    app/
        analyzers/      Technical analysis rules
        core/           Scanning and integrity engine
        parsers/        File format parsers
        gui/            Desktop application
        reports/        Report generators

    shared/             Metadata marker databases
    scripts/            Development utilities
    tests/              Automated test suite

    main.py             Command-line entry point
    run_gui.py          Desktop entry point
    build_gui.ps1       Windows build script

## Technology Stack

- Python
- PySide6
- Pillow
- pillow-heif
- pypdf
- defusedxml
- SQLite
- Rich
- PyInstaller
- pytest
- Ruff

## Installation

Create a virtual environment:

    python -m venv .venv

Install application dependencies:

    .venv\Scripts\python.exe -m pip install -r requirements.txt

Launch the desktop application:

    .venv\Scripts\python.exe run_gui.py

## Command-Line Interface

Inspect a file:

    python main.py document.pdf

Inspect a directory recursively:

    python main.py documents --recursive

Export a JSON report:

    python main.py document.pdf --report json

## Development

Install development dependencies:

    python -m pip install -r requirements-dev.txt

Run the automated test suite:

    python -m pytest -q

## Windows Build

Build the standalone executable:

    powershell -ExecutionPolicy Bypass -File build_gui.ps1

The executable will be available in the dist directory.

## Testing

The current development version has passed 210 automated tests.

Test coverage includes:

- File integrity
- File format detection
- Metadata extraction
- Analysis rules
- Archive inspection
- XML security
- Provenance indicators
- Document comparison
- Metadata cleaning
- Application settings
- Desktop interface

## Roadmap

- Windows public alpha
- Native iOS application
- Desktop document comparison interface
- Extended file format support
- Expanded metadata marker databases
- Improved provenance validation
- Cross-platform testing

## Important Limitations

Metadata indicators are not definitive proof of AI-generated
content, authorship, or document manipulation.

Metadata may be incomplete, removed, inherited from templates,
or modified by legitimate software.

Provenance indicators do not constitute cryptographic
verification of digital signatures or Content Credentials.

Metadata cleaning does not guarantee anonymity or the removal
of all identifying information.

The application is currently in alpha development.

## Privacy

File processing is performed locally.

Users should review exported reports before sharing them,
as reports may contain sensitive document metadata.

Independent software development project.
## License

AI Metadata Inspector is released under the MIT License.
See [LICENSE](LICENSE) for details.
![License](https://img.shields.io/badge/license-MIT-green)