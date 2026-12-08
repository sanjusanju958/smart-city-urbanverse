@echo off
setlocal enabledelayedexpansion

echo ========================================================
echo   UrbanVerse - Generative AI Smart City Platform
echo ========================================================
echo.

:: 1. Check Python installation
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in your system PATH.
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

:: 2. Check / create virtual environment
if not exist "venv\Scripts\activate.bat" (
    echo [1/3] Creating virtual environment (venv)...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [2/3] Installing dependencies...
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

:: 3. Create .env if missing
if not exist ".env" (
    if exist ".env.example" (
        echo [INFO] Creating local .env from template...
        copy .env.example .env >nul
    )
)

:: 4. Launch development server
echo.
echo [3/3] Starting UrbanVerse Development Server...
echo.
echo ========================================================
echo   Open in your browser: http://127.0.0.1:8000/
echo   Demo Login: admin@urbanverse.local / AdminPass2026!
echo   Public Viewer: Open without login at /workspace/viewer/
echo ========================================================
echo.

python manage.py runserver

pause

