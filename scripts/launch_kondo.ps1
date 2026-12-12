<#
.SYNOPSIS
    Launches Kondo (GUI or Interactive CLI) for development project cleanup.
.PARAMETER Mode
    'gui' for Kondo-UI desktop app, 'cli' for terminal cleaner.
.PARAMETER TargetPath
    Directory to clean (defaults to D:\DEV or active workspace).
#>
param (
    [string]$Mode = "gui",
    [string]$TargetPath = ""
)

$ErrorActionPreference = "Continue"

# Resolve target path
if (-not $TargetPath) {
    if (Test-Path "D:\DEV") {
        $TargetPath = "D:\DEV"
    } else {
        $TargetPath = (Get-Location).Path
    }
}

# Resolve binaries
$wingetLinks = "$env:LOCALAPPDATA\Microsoft\WinGet\Links"
$kondoExe = (Get-Command kondo.exe -ErrorAction SilentlyContinue).Source
if (-not $kondoExe -and (Test-Path "$wingetLinks\kondo.exe")) {
    $kondoExe = "$wingetLinks\kondo.exe"
}

$kondoUiExe = (Get-Command kondo-ui.exe -ErrorAction SilentlyContinue).Source
if (-not $kondoUiExe -and (Test-Path "$wingetLinks\kondo-ui.exe")) {
    $kondoUiExe = "$wingetLinks\kondo-ui.exe"
}

if ($Mode -eq "gui") {
    if (-not $kondoUiExe) {
        Write-Warning "Kondo-UI not found. Attempting install via winget..."
        winget install --id tbillington.kondo.ui --accept-source-agreements --accept-package-agreements
        $kondoUiExe = "$wingetLinks\kondo-ui.exe"
    }
    
    if (Test-Path $kondoUiExe) {
        Write-Host "[+] Launching Kondo GUI Desktop Application..." -ForegroundColor Cyan
        Start-Process -FilePath $kondoUiExe -WorkingDirectory $TargetPath
    } else {
        Write-Error "Could not find or install kondo-ui.exe."
    }
} else {
    if (-not $kondoExe) {
        Write-Warning "Kondo CLI not found. Attempting install via winget..."
        winget install --id tbillington.kondo --accept-source-agreements --accept-package-agreements
        $kondoExe = "$wingetLinks\kondo.exe"
    }
    
    if (Test-Path $kondoExe) {
        Write-Host "[+] Launching Kondo Terminal Cleaner for: $TargetPath ..." -ForegroundColor Cyan
        & $kondoExe --single-key "$TargetPath"
    } else {
        Write-Error "Could not find or install kondo.exe."
    }
}

