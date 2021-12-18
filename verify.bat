@echo off
setlocal
cd /d "%~dp0"
if not "%~1"=="" if /i not "%~1"=="fast" if /i not "%~1"=="full" exit /b 2
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
set "PYTEST_DISABLE_PLUGIN_AUTOLOAD=1"
set "LAB_NODE=%CD%\.tools\node-v24.22.3-win-x64\node.exe"
setlocal
set "TEMP=%CD%\.runtime"
set "TMP=%TEMP%"
set "HOME=%TEMP%"
set "USERPROFILE=%TEMP%"
".venv\Scripts\python.exe" -m pytest -q || exit /b 1
endlocal
if /i "%~1"=="full" (
 ".venv\Scripts\python.exe" scripts/browser.py || exit /b 1
)
exit /b 0
