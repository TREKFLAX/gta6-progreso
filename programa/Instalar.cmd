@echo off
chcp 65001 >nul
title Instalar TREKFLAX GTAHUB
cd /d "%~dp0"
"%~dp0python\python.exe" -X utf8 "%~dp0trekflax_gtahub.py" --instalar
echo.
pause
