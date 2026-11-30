@echo off
REM Network NOC Platform - Backup Script

cd /d "%~dp0"

echo ============================================
echo Network NOC Platform - Creating Backup...
echo ============================================

REM Create backup directory if not exists
if not exist "backups" mkdir backups

REM Generate timestamp
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set datetime=%%I
set timestamp=%datetime:~0,4%-%datetime:~4,2%-%datetime:~6,2%_%datetime:~8,2%-%datetime:~10,2%-%datetime:~12,2%

set BACKUP_DIR=backups\backup_%timestamp%
mkdir %BACKUP_DIR%

echo Backing up database...
if exist "data\noc.db" (
    copy "data\noc.db" "%BACKUP_DIR%\noc.db" >nul
    echo Database backed up
) else (
    echo WARNING: Database file not found
)

echo Backing up configuration...
if exist ".env" (
    copy ".env" "%BACKUP_DIR%\.env" >nul
)

if exist "config" (
    xcopy "config" "%BACKUP_DIR%\config\" /E /I /H /Y >nul
)

echo Backing up logs...
if exist "logs" (
    xcopy "logs" "%BACKUP_DIR%\logs\" /E /I /H /Y >nul
)

echo Backing up credentials (encrypted)...
if exist "credentials" (
    xcopy "credentials" "%BACKUP_DIR%\credentials\" /E /I /H /Y >nul
)

echo Creating backup manifest...
echo Backup created: %date% %time% > "%BACKUP_DIR%\manifest.txt"
echo Database: noc.db >> "%BACKUP_DIR%\manifest.txt"
echo Config: .env, config\ >> "%BACKUP_DIR%\manifest.txt"
echo Logs: logs\ >> "%BACKUP_DIR%\manifest.txt"
echo Credentials: credentials\ >> "%BACKUP_DIR%\manifest.txt"

echo.
echo ============================================
echo Backup completed successfully!
echo Location: %BACKUP_DIR%
echo ============================================
pause
