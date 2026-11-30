@echo off
REM Network NOC Platform - System Health Check

cd /d "%~dp0"

echo ============================================
echo Network NOC Platform - System Check
echo ============================================

echo.
echo [1] Checking Python installation...
where python >nul 2>nul
if errorlevel 1 (
    echo FAIL: Python not found in PATH
) else (
    for /f "tokens=2 delims=. " %%a in ('python --version 2^>^&1') do set PY_MAJOR=%%a
    for /f "tokens=3 delims=. " %%a in ('python --version 2^>^&1') do set PY_MINOR=%%a
    echo OK: Python %PY_MAJOR%.%PY_MINOR% found
)

echo.
echo [2] Checking project structure...
if exist "scripts\start_noc.py" (echo OK: scripts/start_noc.py) else (echo FAIL: scripts/start_noc.py missing)
if exist "core\config.py" (echo OK: core/config.py) else (echo FAIL: core/config.py missing)
if exist "core\logging.py" (echo OK: core/logging.py) else (echo FAIL: core/logging.py missing)
if exist "app\models\engineer.py" (echo OK: app/models/engineer.py) else (echo FAIL: app/models/engineer.py missing)
if exist "app\models\change_request.py" (echo OK: app/models/change_request.py) else (echo FAIL: app/models/change_request.py missing)
if exist "app\models\asset.py" (echo OK: app/models/asset.py) else (echo FAIL: app/models/asset.py missing)
if exist "app\models\customer.py" (echo OK: app/models/customer.py) else (echo FAIL: app/models/customer.py missing)

echo.
echo [3] Checking data directories...
if exist "data" (echo OK: data/ directory) else (echo WARN: data/ directory missing)
if exist "logs" (echo OK: logs/ directory) else (echo WARN: logs/ directory missing)
if exist "backups" (echo OK: backups/ directory) else (echo WARN: backups/ directory missing)
if exist "credentials" (echo OK: credentials/ directory) else (echo WARN: credentials/ directory missing)
if exist "config" (echo OK: config/ directory) else (echo WARN: config/ directory missing)

echo.
echo [4] Checking database...
if exist "data\noc.db" (
    echo OK: Database file exists
    for %%I in (data\noc.db) do echo   Size: %%~zI bytes
) else (
    echo WARN: Database file not found (will be created on first run)
)

echo.
echo [5] Checking configuration...
if exist ".env" (
    echo OK: .env file exists
) else (
    echo WARN: .env file not found (copy from .env.example)
)

echo.
echo [6] Checking Python dependencies...
python -c "import fastapi, uvicorn, sqlalchemy, passlib, jose, pydantic" 2>nul
if errorlevel 1 (
    echo FAIL: Some dependencies missing (run: pip install -r requirements.txt)
) else (
    echo OK: Core dependencies installed
)

echo.
echo [7] Checking Windows services...
sc query "NetworkNOC" >nul 2>&1
if errorlevel 1 (
    echo INFO: NetworkNOC service not installed
) else (
    echo OK: NetworkNOC service installed
)

echo.
echo ============================================
echo System check completed
echo ============================================
pause
