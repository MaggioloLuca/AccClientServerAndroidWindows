@echo off
title ACC Dashboard Server
cd /d "%~dp0"
.venv\Scripts\python -m accdash_server.main %*
echo.
pause
