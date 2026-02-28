@echo off
echo ============================================
echo   AI Fitness Coach - Local Docker Platform
echo ============================================
echo.
echo Checking prerequisites...

where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker is not installed or not in PATH.
    echo Please install Docker Desktop from https://www.docker.com/products/docker-desktop
    exit /b 1
)

docker info >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker Desktop is not running. Please start it.
    exit /b 1
)

echo Docker detected. Starting all services...
echo.

cd /d "%~dp0\..\infrastructure\docker"
docker compose up --build -d

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Failed to start services. Check the output above.
    exit /b 1
)

echo.
echo ============================================
echo   Services Starting Up
echo ============================================
echo.
echo   API Gateway:       http://localhost:8080
echo   Admin Portal API:  http://localhost:3001
echo   pgAdmin:           http://localhost:5050
echo     (admin@fitness.local / admin)
echo.
echo   PostgreSQL:        localhost:5432
echo   Firebase Emulator: localhost:9099
echo.
echo   --- Backend Services ---
echo   User Service:      http://localhost:8001
echo   Health Service:    http://localhost:8002
echo   Coaching Service:  http://localhost:8003
echo   Chat Service:      http://localhost:8004
echo   Voice Service:     http://localhost:8005
echo   ML Prediction:     http://localhost:8006
echo   Admin Service:     http://localhost:8007
echo   Knowledge Service: http://localhost:8008
echo   Rules Service:     http://localhost:8009
echo.
echo   --- Frontend Apps (run separately) ---
echo   AI Fitness Coach:  cd apps\ai-fitness-coach ^& npm run dev
echo.
echo Run 'scripts\local-logs.bat' to view logs.
echo Run 'scripts\local-stop.bat' to stop all services.
echo ============================================
