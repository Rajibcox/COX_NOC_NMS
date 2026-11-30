@echo off
REM Network NOC Platform - Windows Shutdown Script

cd /d "%~dp0"

echo ============================================
echo Network NOC Platform - Stopping...
echo ============================================

REM Find and stop Python processes running our scripts
for /f "tokens=2" %%i in ('tasklist /FI "IMAGENAME eq python.exe" /FO CSV ^| findstr /I "start_noc"') do (
    set PID=%%i
    set PID=%PID:"=%
    echo Stopping process %PID%...
    taskkill /PID %PID% /T /F
)

REM Also stop any remaining python processes related to NOC
taskkill /FI "WINDOWTITLE eq *NOC*" /F 2>nul

echo.
echo NOC Platform stopped.
echo ============================================
pause
