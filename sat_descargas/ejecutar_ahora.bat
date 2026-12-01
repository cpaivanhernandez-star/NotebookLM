@echo off
REM Ejecucion manual con navegador visible (util para la primera prueba).
cd /d "%~dp0"
".venv\Scripts\python.exe" sat_descargas.py ejecutar --forzar --visible %*
pause
