@echo off
REM Network NOC Platform - Windows Startup Script
REM This script starts the NOC platform on Windows

cd /d "%~dp0"

echo ============================================
echo Network NOC Platform - Starting...
echo ============================================

REM Check Python installation
where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python not found in PATH
    echo Please install Python 3.10+ and add to PATH
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2 delims=. " %%a in ('python --version 2^>^&1') do set PY_MAJOR=%%a
for /f "tokens=3 delims=. " %%a in ('python --version 2^>^&1') do set PY_MINOR=%%a

if %PY_MAJOR% LSS 3 (
    echo ERROR: Python 3.10+ required, found %PY_MAJOR%.%PY_MINOR%
    pause
    exit /b 1
)
if %PY_MAJOR% EQU 3 if %PY_MINOR% LSS 10 (
    echo ERROR: Python 3.10+ required, found 3.%PY_MINOR%
    pause
    exit /b 1
)

echo Python version OK: 3.%PY_MINOR%

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Upgrade pip
python -m pip install --upgrade pip >nul 2>&1

REM Install/upgrade dependencies
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo WARNING: Some dependencies failed to install
    echo Continuing anyway...
)

REM Initialize database if needed
if not exist "data\noc.db" (
    echo Initializing database...
    python -c "from core.config import validate_startup; validate_startup()"
    echo Database initialized
)

REM Start the application
echo.
echo ============================================
echo Starting Network NOC Platform...
echo Dashboard will be available at: http://127.0.0.1:8000
echo Press Ctrl+C to stop
echo ============================================
echo.

python scripts/start_noc.py

echo.
echo NOC Platform stopped.
pause
