@echo off
cd /d "%~dp0..\..\.."
if not exist ".venv\Scripts\python.exe" (
    echo Run setup.bat to prepare the project environment.
    exit /b 1
)
".venv\Scripts\python.exe" -m gnss_shield.uplink dashboard %*
