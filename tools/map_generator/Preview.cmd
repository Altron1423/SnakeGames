@echo off
setlocal
cd /d "%~dp0"
set "PY=..\..\.venv\Scripts\python.exe"
if exist "%PY%" goto run
set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if defined VIRTUAL_ENV if exist "%PY%" goto run
py -3.12 -V >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -B map_generator.py --view %*
goto done
:fallback
set "PY=python"
:run
"%PY%" -B map_generator.py --view %*
:done
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" echo Check Python 3.12 and README.md in tools/map_generator.
pause
exit /b %RESULT%
