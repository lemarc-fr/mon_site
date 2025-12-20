# PowerShell helper to run Ruff lint and format
# Usage:
#   pwsh -NoProfile -File dev_utils/lint.ps1         # check only
#   pwsh -NoProfile -File dev_utils/lint.ps1 --fix   # format + fix issues where safe
#
# Prérequis:
#   - Avoir un virtualenv dans .venv, venv ou env (recommandé)
#   - pip install -r requirements-dev.txt (dans ce venv)
#   - Optionnel: pre-commit install

param(
  [switch]$fix
)

# Resolve project root (this script sits under dev_utils)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
Set-Location $RepoRoot

# Try to activate a virtualenv if present (.venv, venv, env)
$VenvCandidates = @(".venv", "venv", "env")
$Activated = $false
foreach ($v in $VenvCandidates) {
  $activatePath = Join-Path $RepoRoot (Join-Path $v "Scripts\Activate.ps1")
  if (Test-Path $activatePath) {
    Write-Host "[lint] Activation du virtualenv: $v" -ForegroundColor Cyan
    . $activatePath  # dot-source to modify current session
    $Activated = $true
    break
  }
}
if (-not $Activated) {
  Write-Host "[lint] Aucun virtualenv trouvé (.venv, venv, env). Utilisation de l'environnement système." -ForegroundColor Yellow
}

# Run formatter first if --fix is passed
if ($fix) {
  Write-Host "[lint] ruff format ." -ForegroundColor Cyan
  ruff format .
  Write-Host "[lint] ruff check . --fix" -ForegroundColor Cyan
  ruff check . --fix
} else {
  Write-Host "[lint] ruff check ." -ForegroundColor Cyan
  ruff check .
}
