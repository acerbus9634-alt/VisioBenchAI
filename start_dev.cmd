@echo off
REM VisioBench AI - double-click launcher.
REM Runs start_dev.ps1 with a per-process execution policy bypass, so the
REM system-wide PowerShell script policy never blocks startup.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_dev.ps1" %*
echo.
pause
