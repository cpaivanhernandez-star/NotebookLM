@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Renombrando los PDF ya descargados al formato  AAAAMMDD DOC RFC.pdf ...
echo.
".venv\Scripts\python.exe" sat_descargas.py renombrar
echo.
pause
