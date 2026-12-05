param([switch]$Offline, [string]$Python = "python")
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    & $Python -c "import sys; assert sys.version_info[:2] in [(3,11),(3,12)], 'Python 3.11 or 3.12 required'"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $Python -m venv .venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    $venv = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
    if ($Offline) { & $venv -m pip install --no-index --find-links wheelhouse 'aethergeometry[studio]' }
    else { & $venv -m pip install '.[studio]' }
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $venv -m aethergeometry doctor
    exit $LASTEXITCODE
} finally { Pop-Location }
