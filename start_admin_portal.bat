@echo off
cd /d "%~dp0"
echo Starting CropGuard Standalone Admin Portal on http://127.0.0.1:5001 ...
".\.venv\Scripts\python.exe" admin_portal\app.py
pause
