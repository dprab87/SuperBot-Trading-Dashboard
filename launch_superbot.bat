@echo off
echo.
echo ==========================================
echo   SuperBot - Desktop Trading Platform
echo ==========================================
echo.

cd /d "%~dp0"

echo Starting SuperBot Desktop Application...
echo.

REM Launch the desktop app
python desktop_app.py

if errorlevel 1 (
    echo.
    echo ERROR: Failed to start SuperBot
    echo Make sure Python and required packages are installed
    pause
)
