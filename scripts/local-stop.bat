@echo off
echo Stopping AI Fitness Coach platform...
cd /d "%~dp0\..\infrastructure\docker"
docker compose down

if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to stop services. Check Docker Desktop.
    exit /b 1
)

echo All services stopped.
