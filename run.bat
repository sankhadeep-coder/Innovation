@echo off
setlocal
title Spider-Tracker Launcher
cd /d "%~dp0"

echo ============================================================
echo   SPIDER-TRACKER: WEB-SLINGER CCTV AI
echo   Initializing Command Center...
echo ============================================================
echo.

:: Check for virtual environment
if not exist "venv\Scripts\uvicorn.exe" (
    echo [ERROR] Virtual environment not found at:
    echo %~dp0venv\Scripts\uvicorn.exe
    pause
    exit /b 1
)

:: Check for frontend
if not exist "frontend\package.json" (
    echo [ERROR] Frontend folder not found at:
    echo %~dp0frontend
    pause
    exit /b 1
)

:: Launch Backend
echo [1/3] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "Spider-Tracker Backend (FastAPI)" cmd /k "cd /d "%~dp0" && set PYTHONPATH=. && .\venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

:: Launch Frontend
echo [2/3] Starting Vite Frontend on http://127.0.0.1:5173 ...
start "Spider-Tracker Frontend (React + Vite)" cmd /k "cd /d "%~dp0frontend" && npm run dev -- --host 127.0.0.1 --port 5173"

:: Wait for servers to initialize
echo [3/3] Waiting for servers to start...
timeout /t 4 /nobreak >nul

:: Open browser
echo.
echo [*] Opening Spider-Tracker Command Center in your default browser...
start http://127.0.0.1:5173/

echo.
echo ============================================================
echo   SPIDER-TRACKER IS ONLINE!
echo.
echo   UI:       http://127.0.0.1:5173/
echo   API:      http://127.0.0.1:8000/
echo   API Docs: http://127.0.0.1:8000/docs
echo ============================================================
echo.
echo Both services are now running in separate windows.
echo To shut down Spider-Tracker, simply close those two windows.
echo.
pause
