@echo off
chcp 65001 >nul
title Quitar TREKFLAX GTA6
cd /d "%~dp0"
"%~dp0python\python.exe" -X utf8 "%~dp0trekflax_gta6.py" --quitar
echo.
pause
