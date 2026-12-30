@echo off
setlocal
cd /d "%~dp0"
call run.bat --source replay --dry-run
exit /b %errorlevel%
