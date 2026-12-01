@echo off
REM Instalacion unica. Requiere Python 3.11 o superior (python.org).
cd /d "%~dp0"
py -3 -m venv .venv || goto :error
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
".venv\Scripts\python.exe" -m playwright install chromium || goto :error
if not exist config.toml copy config.ejemplo.toml config.toml
echo.
echo Instalacion terminada. Edite config.toml y luego guarde las contrasenas:
echo   .venv\Scripts\python.exe sat_descargas.py guardar-contrasena SU_RFC
pause
exit /b 0
:error
echo Hubo un error en la instalacion.
pause
exit /b 1
