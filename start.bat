@echo off
title Yad2 Apartment Finder

echo ============================================
echo   Yad2 Apartment Finder - Starting up...
echo ============================================
echo.

:: Check Python - verify it actually runs (not just the Windows Store stub)
set PYTHON_CMD=

:: Try 'py' launcher first
py --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=py
    goto python_found
)

:: Try 'python'
python --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON_CMD=python
    goto python_found
)

echo [ERROR] Python 3.11+ not found or not working.
echo.
echo  Please:
echo   1. Download Python from https://python.org/downloads
echo   2. During install, CHECK "Add python.exe to PATH"
echo   3. Go to Settings ^> Apps ^> Advanced app settings ^> App execution aliases
echo      and turn OFF python.exe and python3.exe
echo   4. Re-run this script
echo.
pause
exit /b 1

:python_found

:: Check Node.js - also add common install paths to PATH
set "NODE_PATH=C:\Program Files\nodejs"
if exist "%NODE_PATH%\node.exe" (
    set "PATH=%PATH%;%NODE_PATH%"
)
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Please install Node.js 18+ from nodejs.org
    pause
    exit /b 1
)

:: Check .env file
if not exist "%~dp0backend\.env" (
    echo [WARN] No .env file found in backend\. Copying from .env.example...
    copy "%~dp0backend\.env.example" "%~dp0backend\.env"
    echo Please edit backend\.env with your API keys, then restart.
    notepad "%~dp0backend\.env"
    pause
    exit /b 0
)

:: Install Python dependencies (only if needed)
if not exist "%~dp0backend\venv" (
    echo [INFO] Creating Python virtual environment...
    %PYTHON_CMD% -m venv "%~dp0backend\venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. Check your Python installation.
        pause
        exit /b 1
    )
    echo [INFO] Installing Python dependencies...
    call "%~dp0backend\venv\Scripts\activate.bat"
    pip install -r "%~dp0backend\requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Failed to install Python dependencies.
        pause
        exit /b 1
    )
) else (
    call "%~dp0backend\venv\Scripts\activate.bat"
)

:: Install frontend dependencies (only if needed)
if not exist "%~dp0frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    cd /d "%~dp0frontend"
    call npm install --silent
)

echo.
echo [INFO] Starting backend on http://localhost:8000
echo [INFO] Starting frontend on http://localhost:5173
echo.
echo  Press Ctrl+C in each window to stop.
echo.

:: Start backend in a new window
start "Yad2 Backend" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate.bat && python -m uvicorn main:app --reload --port 8000"

:: Wait a moment for backend to start
timeout /t 3 /nobreak >nul

:: Start frontend in a new window
start "Yad2 Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

:: Open browser after 5 seconds
timeout /t 5 /nobreak >nul
start http://localhost:5173

echo [INFO] App is starting. Browser will open automatically.
echo [INFO] Close the two terminal windows to stop the app.
pause
