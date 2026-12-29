@echo off
cd /d "%~dp0"
echo ============================================================
echo   CropGuard AI - Exam / New Laptop One-Click Setup
echo ============================================================
echo.

set "PY_CMD="
where py >nul 2>nul
if %errorlevel%==0 (
    py -3.12 -c "import sys" >nul 2>nul && set "PY_CMD=py -3.12"
    if not defined PY_CMD (
        py -3 -c "import sys" >nul 2>nul && set "PY_CMD=py -3"
    )
)
if not defined PY_CMD (
    where python >nul 2>nul
    if %errorlevel%==0 (
        python -c "import sys" >nul 2>nul && set "PY_CMD=python"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python 3.10 - 3.12 was not found on this laptop!
    echo Please install Python from https://www.python.org/downloads/
    echo IMPORTANT: Tick "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

echo Using Python: %PY_CMD%
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment (.venv)...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv.
        pause
        exit /b 1
    )
)

echo.
echo Installing lightweight CPU PyTorch + project packages (internet needed once)...
".\.venv\Scripts\python.exe" -m pip install --upgrade pip
".\.venv\Scripts\python.exe" -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
    echo [WARNING] CPU PyTorch index failed; trying default PyPI...
)
".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Package installation failed. Check internet connection and retry.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Created .env from .env.example (remember to paste your API/OTP keys).
    )
)

echo.
echo Running quick startup verification...
".\.venv\Scripts\python.exe" -c "import app, wsgi; print('CropGuard AI ready!')"
if errorlevel 1 (
    echo [WARNING] Verification check reported an issue above.
) else (
    echo.
    echo ============================================================
    echo   SETUP COMPLETE!
    echo   1. Double-click start_user_app.bat  (http://127.0.0.1:5000)
    echo   2. Double-click start_admin_portal.bat (http://127.0.0.1:5001)
    echo ============================================================
)
pause
