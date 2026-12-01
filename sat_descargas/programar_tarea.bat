@echo off
REM Crea una tarea diaria a las 08:17. El script solo trabaja a partir del
REM primer dia habil del mes y mientras falte algun documento.
cd /d "%~dp0"
schtasks /Create /F /TN "SAT - CSF y 32-D mensual" /SC DAILY /ST 08:17 ^
  /TR "\"%~dp0.venv\Scripts\pythonw.exe\" \"%~dp0sat_descargas.py\" ejecutar"
if errorlevel 1 (echo No se pudo crear la tarea. & pause & exit /b 1)
echo Tarea creada: "SAT - CSF y 32-D mensual" (diaria 08:17).
pause
