@echo off
REM Network NOC Platform - Restore Script

cd /d "%~dp0"

echo ============================================
echo Network NOC Platform - Restore from Backup
echo ============================================

REM List available backups
echo Available backups:
dir /b /ad backups\backup_* 2>nul
if errorlevel 1 (
    echo No backups found in backups\ directory
    pause
    exit /b 1
)

echo.
set /p BACKUP_NAME="Enter backup folder name to restore (e.g., backup_2026-01-15_14-30-00): "

if not exist "backups\%BACKUP_NAME%" (
    echo ERROR: Backup folder not found: backups\%BACKUP_NAME%
    pause
    exit /b 1
)

echo.
echo WARNING: This will overwrite current database and configuration!
set /p CONFIRM="Are you sure you want to restore from %BACKUP_NAME%? (Y/N): "

if /I not "%CONFIRM%"=="Y" (
    echo Restore cancelled.
    pause
    exit /b 1
)

echo.
echo Stopping NOC Platform if running...
call STOP_NOC.bat

echo.
echo Restoring database...
if exist "backups\%BACKUP_NAME%\noc.db" (
    copy "backups\%BACKUP_NAME%\noc.db" "data\noc.db" /Y >nul
    echo Database restored
) else (
    echo WARNING: Database file not found in backup
)

echo Restoring configuration...
if exist "backups\%BACKUP_NAME%\.env" (
    copy "backups\%BACKUP_NAME%\.env" ".env" /Y >nul
    echo .env restored
)

if exist "backups\%BACKUP_NAME%\config" (
    xcopy "backups\%BACKUP_NAME%\config" "config\" /E /I /H /Y >nul
    echo Config restored
)

echo Restoring credentials...
if exist "backups\%BACKUP_NAME%\credentials" (
    xcopy "backups\%BACKUP_NAME%\credentials" "credentials\" /E /I /H /Y >nul
    echo Credentials restored
)

echo Restoring logs...
if exist "backups\%BACKUP_NAME%\logs" (
    xcopy "backups\%BACKUP_NAME%\logs" "logs\" /E /I /H /Y >nul
    echo Logs restored
)

echo.
echo ============================================
echo Restore completed successfully!
echo You can now start the NOC Platform with START_NOC.bat
echo ============================================
pause
