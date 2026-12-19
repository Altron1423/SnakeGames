@echo off
setlocal
cd /d "%~dp0"
set "PY=..\..\.venv\Scripts\python.exe"
if exist "%PY%" goto run
set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if defined VIRTUAL_ENV if exist "%PY%" goto run
py -3.12 -V >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -B play_map.py %*
goto done
:fallback
set "PY=python"
:run
"%PY%" -B play_map.py %*
:done
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" echo Check Python 3.12 and README.md in tools/map_generator.
if not "%RESULT%"=="0" pause
exit /b %RESULT%
