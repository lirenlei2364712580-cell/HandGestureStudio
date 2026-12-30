@echo off
setlocal
cd /d "%~dp0"
call run.bat --dry-run
exit /b %errorlevel%
