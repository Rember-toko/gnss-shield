@echo off
setlocal
title GNSS Shield Simulator
pushd "%~dp0..\..\.."
if errorlevel 1 exit /b 1

if not exist ".venv\Scripts\python.exe" (
    echo GNSS Shield's Python environment is missing.
    echo Follow the installation steps in README.md, then run start.bat again.
    popd
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "scripts\launch.py" %*
set "GNSS_SHIELD_EXIT=%ERRORLEVEL%"
popd
if not "%GNSS_SHIELD_EXIT%"=="0" (
    echo.
    echo Startup failed. Review the message above and README.md.
    pause
)
exit /b %GNSS_SHIELD_EXIT%
