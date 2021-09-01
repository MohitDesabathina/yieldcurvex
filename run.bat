@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
".venv\Scripts\python.exe" launch.py
exit /b %ERRORLEVEL%
