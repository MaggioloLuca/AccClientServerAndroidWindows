@echo off
cd /d "%~dp0.."
server\.venv\Scripts\python tools\mock_client.py %*
echo.
pause
