
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Virtual environment not found"
}

$version = & $python -c "from app.version import APP_VERSION; print(APP_VERSION)"

if ($LASTEXITCODE -ne 0) {
    throw "Unable to read application version"
}

Write-Host "Building AI Metadata Inspector v$version"

& $python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "AI-Metadata-Inspector-v$version" `
    --icon "app/gui/assets/app_icon.ico" `
    --add-data "shared:shared" `
    --add-data "app/gui/styles:app/gui/styles" `
    --add-data "app/gui/assets:app/gui/assets" `
    --collect-all "pillow_heif" `
    run_gui.py

if ($LASTEXITCODE -ne 0) {
    throw "Build failed"
}

Write-Host "Build completed successfully" -ForegroundColor Green
