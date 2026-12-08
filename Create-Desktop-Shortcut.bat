@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
title Setup VXNQR Smart Cleaner Pro Shortcut

set "ROOT_DIR=%~dp0"
set "TARGET_BAT=%ROOT_DIR%VXNQR-Smart-Cleaner-Pro.bat"
set "ICON_FILE=%ROOT_DIR%assets\icon.ico"

if not exist "%TARGET_BAT%" (
    echo [ERROR] Khong tim thay VXNQR-Smart-Cleaner-Pro.bat trong thu muc hien tai.
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; $ws=New-Object -ComObject WScript.Shell; $desktop=[Environment]::GetFolderPath('Desktop'); $lnk=Join-Path $desktop 'VXNQR Smart Cleaner Pro.lnk'; $sc=$ws.CreateShortcut($lnk); $sc.TargetPath=$env:TARGET_BAT; $sc.WorkingDirectory=$env:ROOT_DIR; $sc.Description='VXNQR Smart Deep Cleaner Pro v4.0 - Hybrid Dark-Glass GUI, 9-Scope Deep Uninstaller & 8-Layer Safe Windows Optimizer'; if(Test-Path -LiteralPath $env:ICON_FILE){ $sc.IconLocation=($env:ICON_FILE + ',0') } else { $sc.IconLocation=($env:SystemRoot + '\System32\imageres.dll,102') }; $sc.Save(); $b=[System.IO.File]::ReadAllBytes($lnk); if($b.Length -gt 21){ $b[21]=$b[21] -bor 0x20; [System.IO.File]::WriteAllBytes($lnk,$b) }; Write-Host '[OK] Da tao shortcut kem Icon Logo & quyen Administrator tren Desktop:' -ForegroundColor Green; Write-Host ('     ' + $lnk) -ForegroundColor Cyan"
echo.
pause
exit /b 0
