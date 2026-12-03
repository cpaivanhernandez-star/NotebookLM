# Descarga automática mensual: CSF y Opinión 32-D (SAT)

Descarga cada mes, con la **e.firma de cada empresa**, la **Constancia de Situación Fiscal** y la **Opinión del Cumplimiento (32-D)**, valida el contenido y deja siempre a la mano la versión vigente.

## Cómo funciona

| Paso | Qué hace |
|---|---|
| 1. Calendario | La tarea corre **todos los días a las 08:17**. El script solo trabaja **desde el primer día hábil del mes** y mientras falte algún documento. Si la PC estuvo apagada ese día, se pone al corriente el siguiente día que encienda. |
| 2. Acceso | Entra al portal del SAT con la e.firma (.cer + .key + contraseña) de cada RFC, uno por uno. |
| 3. Descarga | Genera la CSF y la 32-D y captura el PDF que entrega el SAT. |
| 4. Validación | Revisa que el PDF sea del RFC correcto y del documento correcto. Extrae la fecha de emisión y el **sentido de la 32-D** (Positivo / Negativo / Sin obligaciones). |
| 5. Archivo | Guarda `RFC/AAAA/AAAAMMDD CSF RFC.pdf` y `AAAAMMDD 32D RFC.pdf` (p. ej. `20270104 CSF REF050208FK8.pdf`), y actualiza `RFC/VIGENTE CSF RFC.pdf` y `VIGENTE 32D RFC.pdf`. El formato se cambia con `formato_nombre` en `config.toml`. |
| 6. Control | Agrega renglones a `bitacora.csv`, escribe `ULTIMO_RESUMEN.txt` y genera **alertas** si una 32-D sale **negativa** o si una e.firma vence en 45 días o menos. |

Días inhábiles que ya considera: sábados, domingos, art. 74 LFT (1 ene, 1er lunes de feb, 3er lunes de mar, 1 may, 16 sep, 3er lunes de nov, 25 dic, 1 oct sexenal), Jueves y Viernes Santo. Otros días se agregan en `dias_inhabiles_extra`.

## Seguridad

- La e.firma **no sale de su computadora** y **no se sube a ningún repositorio** (el `.gitignore` excluye `.cer`, `.key`, `config.toml`, PDFs y bitácoras).
- La contraseña de la clave privada **no se escribe en ningún archivo**: se guarda en el **Administrador de credenciales de Windows** (o el Llavero de macOS) con el comando `guardar-contrasena`.
- Recomendación: deje los archivos de la e.firma en una carpeta con acceso restringido a su usuario.

## Instalación (una sola vez, Windows)

1. Instale **Python 3.11 o superior** desde python.org (marque "Add Python to PATH").
2. Copie la carpeta `sat_descargas` a su equipo, por ejemplo `C:\Automatizaciones\sat_descargas`.
3. Doble clic en **`instalar.bat`**. Instala las dependencias y el navegador, y crea `config.toml`.
4. Edite **`config.toml`**: carpeta de salida (de preferencia una carpeta sincronizada con Google Drive o OneDrive) y una sección `[[empresas]]` por RFC, con la ruta de su `.cer` y `.key`.
5. Guarde la contraseña de cada e.firma (abra `cmd` en la carpeta):
   ```
   .venv\Scripts\python.exe sat_descargas.py guardar-contrasena AAA010101AAA
   ```
6. Revise que todo esté en orden:
   ```
   .venv\Scripts\python.exe sat_descargas.py verificar
   ```
7. **Primera prueba con el navegador visible** (recomendada, para confirmar que el portal del SAT responde igual que lo previsto):
   ```
   ejecutar_ahora.bat --rfc AAA010101AAA
   ```
8. Si la prueba sale bien, doble clic en **`programar_tarea.bat`** para crear la tarea diaria.

## Uso diario

No hay que hacer nada. Para revisar:
- `ULTIMO_RESUMEN.txt`: resultado de la última corrida, con alertas.
- `bitacora.csv`: historial completo (se abre en Excel).
- `logs\`: detalle técnico y capturas de pantalla si algo falló.

Comandos útiles:

| Comando | Para qué |
|---|---|
| `sat_descargas.py ejecutar` | Modo programado (lo usa la tarea). |
| `sat_descargas.py ejecutar --forzar` | Volver a descargar todo hoy, sin importar la fecha. |
| `sat_descargas.py ejecutar --forzar --solo 32d --rfc AAA010101AAA` | Solo la 32-D de una empresa (por ejemplo, después de regularizar una opinión negativa). |
| `sat_descargas.py ejecutar --visible` | Ver el navegador mientras trabaja. |
| `sat_descargas.py calendario --anio 2027` | Primer día hábil de cada mes. |
| `sat_descargas.py verificar` | Archivos, contraseñas y vigencia de cada e.firma. |

Códigos de salida: `0` todo bien · `1` algún documento no se pudo descargar · `2` alguna 32-D salió negativa.

## Si el SAT cambia su portal

El SAT modifica sus pantallas de vez en cuando. Si una descarga falla:
1. Revise la captura en `logs\` y corra `ejecutar_ahora.bat` para ver en qué paso se detiene.
2. Sin tocar el código, ajuste en `config.toml` la sección `[urls]` (dirección de la página) o `[selectores]` (texto o identificador de un botón). En `config.ejemplo.toml` hay un ejemplo.

## Notas

- Vigencia: la 32-D vale **30 días naturales** a partir de su emisión, así que la descarga mensual la mantiene al día. La CSF no tiene vencimiento formal, pero muchos clientes y bancos la piden con antigüedad máxima de 1 a 3 meses.
- El script no corre en la nube porque necesita la e.firma, que debe quedarse en su equipo.
- Requiere que su sesión de Windows esté iniciada a la hora programada (configuración por defecto de `schtasks`).
