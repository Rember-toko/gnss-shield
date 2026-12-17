@echo off
setlocal
pushd "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup.bat first.
    exit /b 1
)
".venv\Scripts\python.exe" scripts\launch_mission.py %*
set "result=%errorlevel%"
popd
exit /b %result%
