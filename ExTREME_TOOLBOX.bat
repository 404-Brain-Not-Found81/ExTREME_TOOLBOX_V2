@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--classic-console" goto bootstrap
if exist "%SystemRoot%\System32\conhost.exe" (
    start "" "%SystemRoot%\System32\conhost.exe" "%ComSpec%" /d /c call "%~f0" --classic-console
    exit /b 0
)
:bootstrap
set "EXTREME_BATCH_LAUNCH=0"
if /i "%~1"=="--classic-console" set "EXTREME_BATCH_LAUNCH=1"
set "PY=python"
where py.exe >nul 2>nul
if not errorlevel 1 set "PY=py -3"
set "PYTHONNOUSERSITE=1"
%PY% -s -B -m app.backend.dependencies
if errorlevel 1 goto failed
set "EXTREME_DEPENDENCIES_READY=1"
%PY% -s -B main.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo ExTREME_TOOLBOX konnte nicht gestartet werden. Python und Installationsrechte pruefen.
pause
exit /b 1
