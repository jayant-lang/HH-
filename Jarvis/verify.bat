@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
python verify_setup.py
pause
