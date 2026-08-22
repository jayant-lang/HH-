@echo off
echo Starting JARVIS AI Assistant...

REM Set Qt environment variables for proper threading and OpenGL support
set QT_AUTO_SCREEN_SCALE_FACTOR=1
set QT_OPENGL=desktop
set QT_THREAD_PRIORITY_SCALE=1

REM Activate virtual environment
cd /d "%~dp0"
call .venv\Scripts\activate.bat
if %ERRORLEVEL% NEQ 0 (
    echo Error: Failed to activate virtual environment.
    goto error
)

REM Run Jarvis
echo Running JARVIS...
python jarvis.py
if %ERRORLEVEL% NEQ 0 (
    echo Error: JARVIS encountered an error during execution.
    goto error
)

echo JARVIS has been closed.
goto end

:error
echo Please check the error messages above.
echo If you continue to experience issues, please contact support.

:end
pause