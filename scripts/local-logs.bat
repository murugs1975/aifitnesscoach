@echo off
cd /d "%~dp0\..\infrastructure\docker"

if "%1"=="" (
    echo Showing logs for all services (last 50 lines, following)...
    echo Press Ctrl+C to stop.
    echo.
    docker compose logs -f --tail=50
) else (
    echo Showing logs for %1 (last 50 lines, following)...
    echo Press Ctrl+C to stop.
    echo.
    docker compose logs -f --tail=50 %1
)
