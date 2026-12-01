@echo off
REM Descarga la version mas reciente de la automatizacion (no toca config, contrasenas ni PDFs).
echo Actualizando, espere unos segundos...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$z=Join-Path $env:TEMP 'sat.zip'; $d=Join-Path $env:TEMP 'sat_zip'; Invoke-WebRequest 'https://github.com/cpaivanhernandez-star/NotebookLM/archive/refs/heads/claude/wonderful-shannon-95flyn.zip' -OutFile $z; if(Test-Path $d){Remove-Item $d -Recurse -Force}; Expand-Archive $z -DestinationPath $d -Force; $o=Get-ChildItem $d -Directory | Select-Object -First 1; Copy-Item (Join-Path $o.FullName 'sat_descargas') 'C:\Automatizaciones' -Recurse -Force"
echo.
echo Actualizacion terminada.
pause
