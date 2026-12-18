@echo off
setlocal
cd /d "%~dp0"
call "%~dp0Start_BioHPS.cmd" classroom
exit /b %errorlevel%
