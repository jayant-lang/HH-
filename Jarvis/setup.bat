@echo off
echo ========================================
echo  JARVIS - First-time Setup
echo ========================================
echo.

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if %ERRORLEVEL% NEQ 0 (
        echo Failed to create virtual environment. Install Python 3.11+ first.
        goto error
    )
)

echo Activating virtual environment...
call .venv\Scripts\activate.bat
if %ERRORLEVEL% NEQ 0 goto error

echo Installing dependencies...
pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 goto error

echo.
echo Running verification...
python verify_setup.py
goto end

:error
echo Setup failed. Check errors above.
pause
exit /b 1

:end
pause
