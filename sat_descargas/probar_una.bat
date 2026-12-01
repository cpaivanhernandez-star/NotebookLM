@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   PRUEBA CON UNA SOLA EMPRESA (navegador visible)
echo ============================================================
echo.
set /p RFC=Escriba el RFC a probar y presione Enter: 
echo.
echo Se abrira un navegador. NO lo toque: trabaja solo.
echo.
".venv\Scripts\python.exe" sat_descargas.py ejecutar --forzar --visible --rfc %RFC%
echo.
echo ------------------------------------------------------------
type "%USERPROFILE%\Documents\Constancias SAT\ULTIMO_RESUMEN.txt" 2>nul
echo ------------------------------------------------------------
pause
