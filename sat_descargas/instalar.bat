@echo off
REM Instalacion unica. Requiere Python 3.11 o superior (python.org).
cd /d "%~dp0"
echo Instalando... esto tarda de 3 a 10 minutos. No cierre esta ventana.
echo.
py -3 -m venv .venv || goto :error
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
".venv\Scripts\python.exe" -m playwright install chromium || goto :error
echo.
echo ============================================================
echo  Instalacion terminada.
echo  Siguiente paso: doble clic en configurar.bat
echo ============================================================
pause
exit /b 0
:error
echo.
echo Hubo un error en la instalacion. Tome una captura de esta ventana.
pause
exit /b 1
