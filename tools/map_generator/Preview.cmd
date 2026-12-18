@echo off
setlocal
cd /d "%~dp0"
set "PY=..\..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=..\..\SnakeGames-dev\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
if "%~1"=="" (
  "%PY%" -B map_generator.py --view
) else (
  "%PY%" -B map_generator.py "%~1" --view
)
pause
