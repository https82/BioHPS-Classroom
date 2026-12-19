@echo off
setlocal DisableDelayedExpansion
pushd "%~dp0" || goto failed
set "PYTHONUTF8=1"
set "STREAMLIT_BROWSER_GATHER_USAGE_STATS=false"
set "STREAMLIT_SERVER_FILE_WATCHER_TYPE=none"
set "PIP_CACHE_DIR=%CD%\.cache\pip"
if /I "%~1"=="classroom" goto classroom
if not exist "tools\start_demo.py" goto failed
set "LAUNCH_PY="
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 set "LAUNCH_PY=.venv\Scripts\python.exe"
)
if not defined LAUNCH_PY (
  py -3.12 -V >nul 2>&1
  if not errorlevel 1 set "LAUNCH_PY=py -3.12"
)
if not defined LAUNCH_PY (
  py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 set "LAUNCH_PY=py -3"
)
if not defined LAUNCH_PY (
  python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
  if not errorlevel 1 set "LAUNCH_PY=python"
)
if not defined LAUNCH_PY goto failed
%LAUNCH_PY% tools\start_demo.py %*
if errorlevel 1 goto failed
popd
exit /b 0
:classroom
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv ".venv"
  ) else (
    py -3 -m venv ".venv"
  )
)
if not exist ".venv\Scripts\python.exe" goto failed
set "PYEXE=%CD%\.venv\Scripts\python.exe"
"%PYEXE%" -c "import streamlit,requests,pptx,pytest; assert streamlit.__version__=='1.66.1'" >nul 2>&1
if errorlevel 1 (
  "%PYEXE%" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto failed
)
"%PYEXE%" tools\create_classroom.py --start
if errorlevel 1 goto classroom_failed
popd
exit /b 0
:classroom_failed
echo Check the classroom settings above. The demo will not be opened.
pause
exit /b 1
:failed
echo BioHPS startup failed. Extract the entire ZIP and check Python 3.12.
echo If offline, open BioHPS_Studio.html from the release files.
if /I "%~1"=="--check" exit /b 1
pause
exit /b 1
