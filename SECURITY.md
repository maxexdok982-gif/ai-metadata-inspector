
# Security Policy

## Project Status

AI Metadata Inspector is currently in alpha development.

The software processes potentially untrusted documents and
images. Security-related issues are treated as a priority.

## Security Principles

- Local file processing.
- Read-only source file inspection.
- SHA-256 integrity verification.
- Restricted XML parsing.
- Archive size and entry limits.
- Protection against accidental source file overwrite.
- Separate output files for metadata cleaning.

## Reporting a Vulnerability

Please use private vulnerability reporting on GitHub
when available.

Do not publish confidential documents, personal metadata,
credentials, or sensitive proof-of-concept files in public
issues.

Use synthetic test documents whenever possible.

## Known Limitations

The application is not a malware sandbox.

File signatures and provenance indicators are not
cryptographically verified.

Metadata cleaning does not guarantee complete anonymization.

Users should inspect exported reports before sharing them.
