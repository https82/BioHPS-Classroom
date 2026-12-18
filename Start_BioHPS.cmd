@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "STREAMLIT_BROWSER_GATHER_USAGE_STATS=false"
set "STREAMLIT_SERVER_FILE_WATCHER_TYPE=none"
set "PIP_CACHE_DIR=%CD%\.cache\pip"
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
if /I "%~1"=="classroom" (
  "%PYEXE%" tools\create_classroom.py --start
  if errorlevel 1 goto classroom_failed
  exit /b 0
)
"%PYEXE%" -m streamlit run app.py --server.address 127.0.0.1 --server.headless false
if errorlevel 1 goto failed
exit /b 0
:classroom_failed
echo Check the classroom settings above. The demo will not be opened.
pause
exit /b 1
:failed
echo BioHPS startup failed. Check Python 3.12 and network access on first launch.
pause
exit /b 1
