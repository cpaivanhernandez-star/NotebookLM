@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   CONFIGURAR - Descarga automatica CSF y 32-D
echo ============================================================
echo.
set "FIRMAS=C:\Firmas"
set "SALIDA=%USERPROFILE%\Documents\Constancias SAT"
echo Carpeta de e.firmas:  %FIRMAS%
echo Carpeta de PDFs:      %SALIDA%
echo.
echo [1/3] Leyendo las e.firmas...
".venv\Scripts\python.exe" sat_descargas.py generar-config "%FIRMAS%" --salida "%SALIDA%"
if errorlevel 1 (echo. & echo No se pudo leer la carpeta de e.firmas. & pause & exit /b 1)
echo.
echo [2/3] Contrasenas de cada e.firma.
echo       Se escriben aqui, en SU computadora. No se ven al escribir.
echo       Se guardan cifradas en el Administrador de credenciales de Windows.
echo.
".venv\Scripts\python.exe" sat_descargas.py guardar-contrasena
echo.
echo [3/3] Revision final...
echo.
".venv\Scripts\python.exe" sat_descargas.py verificar
echo.
pause
