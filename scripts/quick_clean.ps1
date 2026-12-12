# WinStorageGuard - Fast Safe Cleaner
# Thin wrapper: the list of what may be deleted lives in engine/policy.py (single source of truth),
# so this script, the scheduled task and the CLI can never disagree about what is safe.
param([switch]$DryRun, [switch]$IncludeRebuildable)

$root = Split-Path -Parent $PSScriptRoot
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "[!] Python was not found on PATH." -ForegroundColor Red
    exit 1
}

$cliArgs = @("$root\storage_guard.py", "--clean", "--yes")
if ($DryRun) { $cliArgs += "--dry-run" }
if ($IncludeRebuildable) { $cliArgs += "--include-rebuildable" }

& $py.Source @cliArgs
exit $LASTEXITCODE
