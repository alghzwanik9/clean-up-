$Host.UI.RawUI.WindowTitle = "WinStorageGuard - Windows Storage & System Performance Optimizer"

function Show-Menu {
    Clear-Host
    Write-Host "===================================================================" -ForegroundColor Cyan
    Write-Host "    WinStorageGuard - Windows Storage & Performance Optimizer      " -ForegroundColor Yellow
    Write-Host "===================================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host " [1]  Full Disk Analysis            - فحص وتحليل القرص C:" -ForegroundColor White
    Write-Host " [2]  Safe Cache Cleanup            - تنظيف الكاش والملفات المؤقتة فوراً" -ForegroundColor Green
    Write-Host " [3]  Full System Optimization      - تحسين الأداء (SSD TRIM + كاش الشبكة والرام)" -ForegroundColor White
    Write-Host " [4]  Startup Apps Impact           - رصد البرامج التي تبطئ إقلاع الويندوز" -ForegroundColor White
    Write-Host " [5]  System Health Check & SFC     - فحص وإصلاح ملفات النظام عبر SFC/DISM" -ForegroundColor White
    Write-Host " [6]  Deep WinSxS Cleanup - Admin   - تنظيف مخزن مكونات النظام القديمة" -ForegroundColor White
    Write-Host " [7]  Reset Windows Update Cache    - إصلاح وتصفير كاش التحديثات المعلقة" -ForegroundColor White
    Write-Host " [8]  Setup Weekly Automation       - تفعيل الجدولة التلقائية أسبوعياً" -ForegroundColor White
    Write-Host " [9]  Check Automation Status       - فحص حالة الأتمتة المجدولة" -ForegroundColor White
    Write-Host " [10] Remove Automation Schedule    - إلغاء الجدولة التلقائية" -ForegroundColor White
    Write-Host " [11] Launch Kondo GUI (Druid)      - فتح الواجهة الرسومية لتنظيف مشاريع البرمجة" -ForegroundColor Magenta
    Write-Host " [12] Kondo Terminal Cleaner        - تنظيف تفاعلي لمشاريع البرمجة بالطرفية" -ForegroundColor Cyan
    Write-Host " [13] Exit                          - خروج" -ForegroundColor Red
    Write-Host ""
    Write-Host "===================================================================" -ForegroundColor Cyan
}

$baseDir = Split-Path -Parent $PSScriptRoot

while ($true) {
    Show-Menu
    $choice = Read-Host "Enter your choice [1-13]"
    switch ($choice.Trim()) {
        "1" {
            & "$PSScriptRoot\analyze_disk.ps1"
            Pause
        }
        "2" {
            & "$PSScriptRoot\quick_clean.ps1"
            Pause
        }
        "3" {
            & "$PSScriptRoot\optimize_system.ps1"
            Pause
        }
        "4" {
            python "$baseDir\storage_guard.py" --startup
            Pause
        }
        "5" {
            & "$PSScriptRoot\system_health.ps1"
            Pause
        }
        "6" {
            & "$PSScriptRoot\cleanup_winsxs.ps1"
        }
        "7" {
            & "$PSScriptRoot\reset_windows_update.ps1"
            Pause
        }
        "8" {
            & "$PSScriptRoot\setup_automation.ps1"
            Pause
        }
        "9" {
            python "$baseDir\storage_guard.py" --schedule-status
            Pause
        }
        "10" {
            & "$PSScriptRoot\remove_automation.ps1"
            Pause
        }
        "11" {
            Write-Host "`n[+] Launching Kondo GUI Desktop..." -ForegroundColor Magenta
            $wingetKondoUi = "$env:LOCALAPPDATA\Microsoft\WinGet\Links\kondo-ui.exe"
            if (Test-Path $wingetKondoUi) {
                Start-Process -FilePath $wingetKondoUi -WorkingDirectory "D:\DEV"
                Write-Host "    Kondo GUI opened successfully." -ForegroundColor Green
            } else {
                & "$PSScriptRoot\launch_kondo.ps1" -Mode "gui"
            }
            Start-Sleep -Seconds 2
        }
        "12" {
            & "$PSScriptRoot\launch_kondo.ps1" -Mode "cli"
            Pause
        }
        "13" {
            return
        }
        default {
            Write-Warning "Invalid choice, please select a number from 1 to 13."
            Start-Sleep -Seconds 1
        }
    }
}

