param([switch]$Offline, [switch]$Core, [string]$Python = "python", [string]$Venv = ".venv", [string]$Wheelhouse = "wheelhouse")
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $installArgs = @("scripts/install_locked.py", "--venv", $Venv, "--wheelhouse", $Wheelhouse)
    if ($Offline) { $installArgs += "--offline" }
    if ($Core) { $installArgs += "--core" }
    & $Python @installArgs
    exit $LASTEXITCODE
} finally { Pop-Location }
