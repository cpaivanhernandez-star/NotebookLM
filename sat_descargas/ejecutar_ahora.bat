@echo off
chcp 65001 >nul
REM Descarga ahora todo lo pendiente del mes (no repite lo ya descargado).
cd /d "%~dp0"
echo ============================================================
echo   DESCARGAR PENDIENTES DEL MES (todas las empresas)
echo ============================================================
echo.
echo Trabaja en segundo plano, sin abrir navegador.
echo Puede tardar de 2 a 5 minutos por empresa. Puede seguir usando la computadora.
echo NO cierre esta ventana hasta que termine.
echo.
".venv\Scripts\python.exe" sat_descargas.py ejecutar --forzar-fecha %*
echo.
echo ------------------------------------------------------------
type "%USERPROFILE%\Documents\Constancias SAT\ULTIMO_RESUMEN.txt" 2>nul
echo ------------------------------------------------------------
pause
