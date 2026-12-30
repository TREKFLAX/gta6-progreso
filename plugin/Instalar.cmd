@echo off
chcp 65001 >nul
title TREKFLAX GTA6
cd /d "%~dp0"
if not exist "%~dp0python\python.exe" (
  echo Esta carpeta es solo el codigo. Descarga el zip completo desde:
  echo https://github.com/TREKFLAX/gta6-progreso/raw/main/descarga/TREKFLAX-GTA6.zip
  echo.
  pause
  exit /b 1
)
"%~dp0python\python.exe" -X utf8 "%~dp0trekflax_gta6.py" --instalar
echo.
pause
