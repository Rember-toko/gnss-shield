@echo off
setlocal
title GNSS Shield Setup
pushd "%~dp0"
if errorlevel 1 exit /b 1
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements-lock.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --no-deps -e .
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\launch.py --check
if errorlevel 1 goto failed
echo.
echo Setup complete. Use start-mission-control.bat for the college demonstration. See README.md for the dedicated labs.
popd
pause
exit /b 0
:failed
echo.
echo Setup failed. Read the error above and README.md.
popd
pause
exit /b 1
