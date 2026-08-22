@echo off
echo Checking for Python installation...

python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Python is not installed or not in your PATH.
    echo.
    echo Would you like to:
    echo 1. Install Python from Microsoft Store
    echo 2. Download Python installer from python.org
    echo 3. Exit
    echo.
    set /p choice="Enter your choice (1-3): "
    
    if "%choice%"=="1" (
        echo Opening Microsoft Store...
        start ms-windows-store://pdp/?ProductId=9PJPW5LDXLZ5
    ) else if "%choice%"=="2" (
        echo Opening Python download page...
        start https://www.python.org/downloads/windows/
    ) else (
        echo Exiting...
        exit /b 1
    )
    echo.
    echo After installing Python, please run start_jarvis.bat again.
    pause
    exit /b 1
) else (
    echo Python is installed.
    
    echo Checking for required packages...
    pip show pyttsx3 >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        echo Installing required packages...
        pip install -r requirements.txt
        if %ERRORLEVEL% NEQ 0 (
            echo Failed to install required packages.
            pause
            exit /b 1
        )
    )
    
    echo All requirements are met. Starting JARVIS...
    cd /d "%~dp0"
    python jarvis.py
    exit /b 0
)