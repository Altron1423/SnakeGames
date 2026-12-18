@echo off
cd /d "%~dp0"
setlocal
set "PY=..\..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=..\..\SnakeGames-dev\.venv\Scripts\python.exe"
"%PY%" -B play_map.py %*
if errorlevel 1 pause
