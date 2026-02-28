@echo off
echo ============================================
echo   AI Fitness Coach - Reset Local Environment
echo ============================================
echo.
echo WARNING: This will delete all data and volumes!
echo All database data, uploaded files, and container state will be lost.
echo.
set /p confirm="Are you sure? (y/N): "
if /i "%confirm%" NEQ "y" (
    echo Cancelled. No changes made.
    exit /b 0
)

echo.
echo Stopping services and removing volumes...
cd /d "%~dp0\..\infrastructure\docker"
docker compose down -v

if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to reset. Check Docker Desktop.
    exit /b 1
)

echo.
echo All services stopped and data wiped.
echo Run 'scripts\local-start.bat' to start fresh.
