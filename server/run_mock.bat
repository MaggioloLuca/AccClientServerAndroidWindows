@echo off
cd /d "%~dp0"
.venv\Scripts\python -m accdash_server.main --mock
echo.
pause
