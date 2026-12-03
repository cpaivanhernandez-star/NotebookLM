#!/usr/bin/env python3
"""
Descarga automática mensual de documentos del SAT con e.firma:
  - Constancia de Situación Fiscal (CSF)
  - Opinión del Cumplimiento de Obligaciones Fiscales (32-D)

Diseñado para correr en la computadora del usuario (la e.firma nunca sale de
ese equipo). Se programa a diario; el script decide si le toca trabajar:
  * Antes del primer día hábil del mes  -> no hace nada.
  * Desde el primer día hábil en adelante -> descarga lo que falte del mes
    (si la PC estuvo apagada el día 1 hábil, se pone al corriente al siguiente).
  * Si ya se descargó todo el mes          -> no hace nada.

Uso rápido:
  python sat_descargas.py verificar
  python sat_descargas.py guardar-contrasena AAA010101AAA
  python sat_descargas.py ejecutar --forzar --visible --rfc AAA010101AAA
  python sat_descargas.py ejecutar            (modo programado)
  python sat_descargas.py calendario --anio 2027
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import getpass
import json
import logging
import os
import re
import sys
import time
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

BASE = Path(__file__).resolve().parent
ARCHIVO_CONFIG = BASE / "config.toml"
ARCHIVO_ESTADO = BASE / "estado.json"
CARPETA_LOGS = BASE / "logs"
SERVICIO_KEYRING = "sat-descargas-efirma"

DOCUMENTOS = {
    "csf": "Constancia de Situación Fiscal",
    "32d": "Opinión de Cumplimiento 32-D",
}

# Flujo de acceso del portal del SAT. Entrar directo a IdcGeneraConstancia.jsf
# produce "ERROR DE SEGURIDAD": primero hay que iniciar sesión (login_csf) y
# luego pasar por el SessionBroker.
URLS_DEFAULT = {
    "login_csf": "https://login.siat.sat.gob.mx/nidp/idff/sso?id=fiel_Aviso",
    "csf": ("https://rfcampc.siat.sat.gob.mx/app/seg/SessionBroker?url=/PTSC/IdcSiat/autc/"
            "ReimpresionTramite/ConsultaTramite.jsf&parametro=c&idSessionBit=&idSessionBit=null"),
    "csf_pdf": "https://rfcampc.siat.sat.gob.mx/PTSC/IdcSiat/IdcGeneraConstancia.jsf",
    "32d": "https://ptsc32d.clouda.sat.gob.mx/?/reporteOpinion32DContribuyente",
    "32d_pdf": "https://ptsc32d.clouda.sat.gob.mx/RespuestaCompleta/ObtenerRespuestaCompletaPdf",
}

# Cada clave admite varias alternativas; se usa la primera que exista en la
# página. Se pueden sobrescribir en config.toml -> [selectores].
SELECTORES_DEFAULT = {
    "boton_efirma": ["#buttonFiel", "button:has-text('e.firma')",
                     "a:has-text('e.firma')", "input[value*='e.firma']"],
    "archivo_cer": ["#fileCertificate", "input[type=file] >> nth=0"],
    "archivo_key": ["#filePrivateKey", "input[type=file] >> nth=1"],
    "contrasena": ["#privateKeyPassword", "input[type=password]"],
    "enviar": ["#submit", "button:has-text('Enviar')", "input[value='Enviar']"],
    "continuar_aviso": ["button:has-text('Continuar')", "input[value*='Continuar']",
                        "button:has-text('Aceptar')", "input[value*='Aceptar']",
                        "input[type=submit]", "button[type=submit]"],
    "accion_csf": ["button:has-text('Generar Constancia')",
                   "input[value*='Generar Constancia']",
                   "a:has-text('Generar Constancia')"],
    "accion_32d": ["button:has-text('Descargar')", "a:has-text('Descargar')",
                   "button:has-text('Generar')", "input[value*='Generar']"],
}

log = logging.getLogger("sat")


# --------------------------------------------------------------------------
# Calendario: días inhábiles y primer día hábil del mes
# --------------------------------------------------------------------------
def _domingo_pascua(anio: int) -> dt.date:
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return dt.date(anio, mes, dia + 1)


def _n_dia_semana(anio: int, mes: int, dia_semana: int, n: int) -> dt.date:
    """n-ésimo día de la semana (0=lunes) del mes."""
    primero = dt.date(anio, mes, 1)
    desfase = (dia_semana - primero.weekday()) % 7
    return primero + dt.timedelta(days=desfase + 7 * (n - 1))


def dias_inhabiles(anio: int, extras: list[str] | None = None) -> set[dt.date]:
    """Descanso obligatorio (art. 74 LFT) + Jueves y Viernes Santo + extras."""
    dias = {
        dt.date(anio, 1, 1),
        _n_dia_semana(anio, 2, 0, 1),   # 1er lunes de febrero
        _n_dia_semana(anio, 3, 0, 3),   # 3er lunes de marzo
        dt.date(anio, 5, 1),
        dt.date(anio, 9, 16),
        _n_dia_semana(anio, 11, 0, 3),  # 3er lunes de noviembre
        dt.date(anio, 12, 25),
    }
    if (anio - 2024) % 6 == 0:          # transmisión del Poder Ejecutivo
        dias.add(dt.date(anio, 10, 1))
    pascua = _domingo_pascua(anio)
    dias |= {pascua - dt.timedelta(days=3), pascua - dt.timedelta(days=2)}
    for texto in extras or []:
        fecha = dt.date.fromisoformat(texto)
        if fecha.year == anio:
            dias.add(fecha)
    return dias


def es_habil(fecha: dt.date, extras: list[str] | None = None) -> bool:
    return fecha.weekday() < 5 and fecha not in dias_inhabiles(fecha.year, extras)


def primer_dia_habil(anio: int, mes: int, extras: list[str] | None = None) -> dt.date:
    fecha = dt.date(anio, mes, 1)
    while not es_habil(fecha, extras):
        fecha += dt.timedelta(days=1)
    return fecha


# --------------------------------------------------------------------------
# Configuración y estado
# --------------------------------------------------------------------------
@dataclass
class Empresa:
    rfc: str
    nombre: str
    certificado: Path
    llave: Path
    documentos: list[str] = field(default_factory=lambda: ["csf", "32d"])


@dataclass
class Config:
    carpeta_salida: Path
    empresas: list[Empresa]
    dias_inhabiles_extra: list[str]
    urls: dict[str, str]
    selectores: dict[str, list[str]]
    tiempo_espera_seg: int = 90
    reintentos: int = 2
    pausa_entre_empresas_seg: int = 5
    formato_nombre: str = "{fecha} {doc} {rfc}"


def cargar_config(ruta: Path = ARCHIVO_CONFIG) -> Config:
    if not ruta.exists():
        sys.exit(f"No existe {ruta}. Copie config.ejemplo.toml como config.toml y llénelo.")
    with ruta.open("rb") as f:
        datos = tomllib.load(f)
    empresas = []
    for e in datos.get("empresas", []):
        empresas.append(Empresa(
            rfc=e["rfc"].strip().upper(),
            nombre=e.get("nombre", e["rfc"]),
            certificado=Path(e["certificado"]).expanduser(),
            llave=Path(e["llave"]).expanduser(),
            documentos=[d.lower() for d in e.get("documentos", ["csf", "32d"])],
        ))
    if not empresas:
        sys.exit("config.toml no tiene ninguna sección [[empresas]].")
    selectores = {k: list(v) for k, v in SELECTORES_DEFAULT.items()}
    for k, v in datos.get("selectores", {}).items():
        selectores[k] = [v] if isinstance(v, str) else list(v)
    return Config(
        carpeta_salida=Path(datos["carpeta_salida"]).expanduser(),
        empresas=empresas,
        dias_inhabiles_extra=list(datos.get("dias_inhabiles_extra", [])),
        urls={**URLS_DEFAULT, **datos.get("urls", {})},
        selectores=selectores,
        tiempo_espera_seg=int(datos.get("tiempo_espera_seg", 90)),
        reintentos=int(datos.get("reintentos", 2)),
        pausa_entre_empresas_seg=int(datos.get("pausa_entre_empresas_seg", 5)),
        formato_nombre=str(datos.get("formato_nombre", "{fecha} {doc} {rfc}")),
    )


def cargar_estado() -> dict:
    if ARCHIVO_ESTADO.exists():
        try:
            return json.loads(ARCHIVO_ESTADO.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.warning("estado.json dañado; se reinicia.")
    return {}


def guardar_estado(estado: dict) -> None:
    ARCHIVO_ESTADO.write_text(json.dumps(estado, indent=2, ensure_ascii=False), encoding="utf-8")


def obtener_contrasena(rfc: str) -> str | None:
    variable = os.environ.get(f"EFIRMA_PWD_{rfc}")
    if variable:
        return variable
    try:
        import keyring
        return keyring.get_password(SERVICIO_KEYRING, rfc)
    except Exception as exc:  # keyring no disponible
        log.debug("keyring no disponible: %s", exc)
        return None


def vigencia_certificado(ruta_cer: Path) -> dt.datetime | None:
    try:
        from cryptography import x509
        datos = ruta_cer.read_bytes()
        try:
            cert = x509.load_der_x509_certificate(datos)
        except ValueError:
            cert = x509.load_pem_x509_certificate(datos)
        return cert.not_valid_after_utc
    except Exception as exc:
        log.debug("No se pudo leer vigencia de %s: %s", ruta_cer, exc)
        return None


# --------------------------------------------------------------------------
# Análisis del PDF descargado
# --------------------------------------------------------------------------
MESES = {m: i for i, m in enumerate(
    ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
     "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"], start=1)}


def _normalizar(texto: str) -> str:
    sin_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sin_acentos.upper())


def analizar_pdf(datos: bytes, rfc: str, tipo: str) -> dict:
    """Extrae datos clave y valida que el PDF corresponda al RFC y documento."""
    resultado = {"valido": False, "sentido": "", "fecha_emision": "", "avisos": []}
    if not datos.startswith(b"%PDF-"):
        resultado["avisos"].append("El archivo no es un PDF.")
        return resultado
    try:
        import io
        from pypdf import PdfReader
        lector = PdfReader(io.BytesIO(datos))
        texto = _normalizar(" ".join((p.extract_text() or "") for p in lector.pages))
    except Exception as exc:
        resultado["avisos"].append(f"No se pudo leer el texto del PDF: {exc}")
        return resultado

    if rfc.upper() not in texto.replace(" ", "") and rfc.upper() not in texto:
        resultado["avisos"].append(f"El RFC {rfc} no aparece en el documento.")

    if tipo == "csf":
        if "CONSTANCIA DE SITUACION FISCAL" not in texto and "CEDULA DE IDENTIFICACION FISCAL" not in texto:
            resultado["avisos"].append("No parece una Constancia de Situación Fiscal.")
    else:
        if "OPINION" not in texto or "CUMPLIMIENTO" not in texto:
            resultado["avisos"].append("No parece una Opinión de Cumplimiento.")
        opciones = r"(INSCRITO SIN OBLIGACIONES|SIN OBLIGACIONES|POSITIVO|POSITIVA|NEGATIVO|NEGATIVA)"
        m = None
        # Se ignoran leyendas condicionales ("si la opinión es en sentido negativo…").
        for patron in (r"SENTIDO:? " + opciones + r"\b",
                       r"(?:ESTATUS|RESULTADO|OPINION):? " + opciones + r"\b",
                       r"\b" + opciones + r"\b"):
            for candidato in re.finditer(patron, texto):
                previo = texto[max(0, candidato.start() - 60):candidato.start()]
                if not re.search(r"\b(SI|EN CASO|CUANDO|DE SER)\b", previo):
                    m = candidato
                    break
            if m:
                break
        if m:
            resultado["sentido"] = m.group(1).replace("POSITIVA", "POSITIVO").replace("NEGATIVA", "NEGATIVO")
        else:
            resultado["avisos"].append("No se identificó el sentido de la opinión.")

    m = re.search(r"\b(\d{1,2}) DE (" + "|".join(MESES) + r") DE (\d{4})\b", texto)
    if m:
        resultado["fecha_emision"] = dt.date(int(m.group(3)), MESES[m.group(2)], int(m.group(1))).isoformat()
    else:
        m = re.search(r"\b(\d{2})/(\d{2})/(\d{4})\b", texto)
        if m:
            resultado["fecha_emision"] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"

    resultado["valido"] = not any("no aparece" in a or "No parece" in a or "no es un PDF" in a
                                  for a in resultado["avisos"])
    return resultado


# --------------------------------------------------------------------------
# Navegador
# --------------------------------------------------------------------------
class CapturaPDF:
    """Escucha descargas y respuestas PDF en todo el contexto (incluye ventanas emergentes)."""

    def __init__(self, contexto):
        self.contexto = contexto
        self.respuestas = []
        self.descargas = []
        contexto.on("response", self._al_responder)
        contexto.on("page", self._al_abrir_pagina)
        for pagina in contexto.pages:
            self._al_abrir_pagina(pagina)

    def _al_abrir_pagina(self, pagina):
        pagina.on("download", lambda descarga: self.descargas.append(descarga))

    def _al_responder(self, respuesta):
        tipo = (respuesta.headers.get("content-type") or "").lower()
        url = respuesta.url.lower()
        if ("pdf" in tipo or url.split("?")[0].endswith(".pdf")
                or "obtenerrespuestacompletapdf" in url):
            self.respuestas.append(respuesta)

    def _revisar(self) -> bytes | None:
        while self.descargas:
            descarga = self.descargas.pop(0)
            try:
                datos = Path(descarga.path()).read_bytes()
                if datos.startswith(b"%PDF-"):
                    return datos
            except Exception as exc:
                log.debug("Descarga ilegible: %s", exc)
        while self.respuestas:
            respuesta = self.respuestas.pop(0)
            try:
                datos = respuesta.body()
                if datos.startswith(b"%PDF-"):
                    return datos
                pdf = _pdf_de_json(datos)
                if pdf:
                    return pdf
            except Exception as exc:
                log.debug("Respuesta PDF sin cuerpo (probablemente es descarga): %s", exc)
        return None

    def esperar(self, pagina, segundos: float) -> bytes | None:
        limite = time.monotonic() + segundos
        while True:
            datos = self._revisar()
            if datos or time.monotonic() >= limite:
                return datos
            pagina.wait_for_timeout(500)

    def detener(self):
        self.contexto.remove_listener("response", self._al_responder)
        self.contexto.remove_listener("page", self._al_abrir_pagina)


def _buscar(pagina, alternativas: list[str], segundos: float = 10, visible: bool = True):
    limite = time.monotonic() + segundos
    while True:
        for selector in alternativas:
            loc = pagina.locator(selector).first
            try:
                if loc.count() and (not visible or loc.is_visible()):
                    return loc
            except Exception:
                continue
        if time.monotonic() >= limite:
            return None
        pagina.wait_for_timeout(400)


def _clic(loc, descripcion: str) -> bool:
    """Da clic; si algo tapa el botón (aviso, 'cargando'), reintenta forzado y no detiene el proceso."""
    for forzar in (False, True):
        try:
            loc.click(timeout=10000, force=forzar)
            return True
        except Exception as exc:
            log.info("  Clic en %s no respondió%s: %s", descripcion, " (forzado)" if forzar else "",
                     str(exc).splitlines()[0][:120])
    return False


def _esperar_carga(pagina, segundos: float = 30):
    try:
        pagina.wait_for_load_state("networkidle", timeout=segundos * 1000)
    except Exception:
        pass


def _pide_login(pagina, sel) -> bool:
    if pagina.locator("input[type=file]").count():
        return True
    return _buscar(pagina, sel["boton_efirma"], segundos=2) is not None


def iniciar_sesion_efirma(pagina, empresa: Empresa, contrasena: str, sel, segundos: float):
    log.info("  Iniciando sesión con e.firma…")
    especifico = sel["contrasena"][0]  # campo de la e.firma (no el de la contraseña CIEC)

    def visible(selector):
        loc = pagina.locator(selector).first
        try:
            return loc.count() and loc.is_visible()
        except Exception:
            return False

    if not visible(especifico):
        boton = _buscar(pagina, sel["boton_efirma"], segundos=10)
        if boton is not None:
            _clic(boton, "e.firma")
            pagina.wait_for_timeout(1500)
        elif not pagina.locator("input[type=file]").count():
            raise RuntimeError("No se encontró la opción de acceso con e.firma.")
    cer = _buscar(pagina, sel["archivo_cer"], segundos=15, visible=False)
    key = _buscar(pagina, sel["archivo_key"], segundos=5, visible=False)
    pwd = _buscar(pagina, [especifico], segundos=10)
    if pwd is None and pagina.locator("input[type=password]:visible").count() == 1:
        pwd = _buscar(pagina, sel["contrasena"][1:], segundos=2)
    if not (cer and key and pwd):
        raise RuntimeError("No se encontraron los campos de e.firma (.cer, .key, contraseña).")
    cer.set_input_files(str(empresa.certificado))
    key.set_input_files(str(empresa.llave))
    pwd.fill(contrasena)
    enviar = _buscar(pagina, sel["enviar"], segundos=10)
    if enviar is None:
        raise RuntimeError("No se encontró el botón Enviar.")
    if not _clic(enviar, "Enviar"):
        raise RuntimeError("No se pudo dar clic en Enviar en el acceso con e.firma.")
    _esperar_carga(pagina, segundos)
    if pagina.locator("input[type=file]").count() and pagina.locator("input[type=password]").count():
        mensaje = ""
        for s in (".alert", ".error", "#msgError", "[role=alert]"):
            loc = pagina.locator(s).first
            if loc.count() and loc.is_visible():
                mensaje = loc.inner_text().strip()
                break
        raise RuntimeError(f"El SAT rechazó el acceso con e.firma. {mensaje}".strip())


def _pdf_de_json(datos: bytes) -> bytes | None:
    """La 32-D llega como JSON con el PDF en base64 (campo ContenidoBase64)."""
    import base64
    try:
        contenido = json.loads(datos).get("ContenidoBase64")
        pdf = base64.b64decode(contenido) if contenido else b""
        return pdf if pdf.startswith(b"%PDF-") else None
    except Exception:
        return None


def _ir(pagina, url: str, cfg: Config):
    """Navega tolerando que la página dispare una descarga en lugar de cargar."""
    try:
        pagina.goto(url, wait_until="domcontentloaded", timeout=cfg.tiempo_espera_seg * 1000)
    except Exception as exc:
        if "Download is starting" not in str(exc) and "net::ERR_ABORTED" not in str(exc):
            raise
    _esperar_carga(pagina, 30)


def _revisar_error_sat(pagina):
    if "Error.jsf" in pagina.url or "error" in pagina.url.lower().split("/")[-1]:
        texto = ""
        try:
            texto = re.sub(r"\s+", " ", pagina.inner_text("body"))[:200]
        except Exception:
            pass
        raise RuntimeError(f"El SAT mostró una página de error ({pagina.url}). {texto}".strip())


def _asegurar_sesion(pagina, empresa, contrasena, cfg: Config):
    sel = cfg.selectores
    if not _pide_login(pagina, sel):
        # Página de aviso previa al formulario de e.firma.
        boton = _buscar(pagina, sel["continuar_aviso"], segundos=5)
        if boton is not None and not pagina.locator("input[type=file]").count():
            _clic(boton, "Continuar")
            _esperar_carga(pagina, 30)
    if _pide_login(pagina, sel):
        iniciar_sesion_efirma(pagina, empresa, contrasena, sel, cfg.tiempo_espera_seg)


def obtener_csf(pagina, contexto, empresa: Empresa, contrasena: str, cfg: Config) -> bytes:
    captura = CapturaPDF(contexto)
    try:
        # 1) Iniciar sesión en la puerta de entrada del SAT.
        _ir(pagina, cfg.urls["login_csf"], cfg)
        _asegurar_sesion(pagina, empresa, contrasena, cfg)
        # 2) Entrar a la aplicación por el SessionBroker (los formularios SAML se envían solos).
        _ir(pagina, cfg.urls["csf"], cfg)
        if _pide_login(pagina, cfg.selectores):
            _asegurar_sesion(pagina, empresa, contrasena, cfg)
            _ir(pagina, cfg.urls["csf"], cfg)
        _revisar_error_sat(pagina)
        # 3) Botón "Generar Constancia".
        accion = _buscar(pagina, cfg.selectores["accion_csf"], segundos=40)
        if accion is None:
            log.info("  No apareció 'Generar Constancia'; se intenta la descarga directa.")
        elif _clic(accion, "Generar Constancia"):
            datos = captura.esperar(pagina, 25)
            if datos:
                return datos
        # 4) Si no se abrió solo, pedir el PDF directamente (la sesión ya quedó lista).
        _ir(pagina, cfg.urls["csf_pdf"], cfg)
        datos = captura.esperar(pagina, cfg.tiempo_espera_seg)
        if not datos:
            _revisar_error_sat(pagina)
            raise RuntimeError("El SAT no entregó el PDF de la Constancia (no apareció 'Generar Constancia').")
        return datos
    finally:
        captura.detener()


def obtener_32d(pagina, contexto, empresa: Empresa, contrasena: str, cfg: Config) -> bytes:
    captura = CapturaPDF(contexto)
    try:
        _ir(pagina, cfg.urls["32d"], cfg)
        _asegurar_sesion(pagina, empresa, contrasena, cfg)
        _esperar_carga(pagina, 40)
        if "ptsc32d" not in pagina.url:
            _ir(pagina, cfg.urls["32d"], cfg)
        _revisar_error_sat(pagina)
        datos = captura.esperar(pagina, 15)  # la aplicación suele pedir el PDF sola
        if datos:
            return datos
        accion = _buscar(pagina, cfg.selectores["accion_32d"], segundos=5)
        if accion is not None and _clic(accion, "Descargar 32-D"):
            datos = captura.esperar(pagina, 30)
            if datos:
                return datos
        # Pedir el PDF con la sesión ya iniciada, como lo hace la propia aplicación.
        import uuid
        cuerpo = {"canal": "G", "curp": "", "idCorrelacion": str(uuid.uuid4()), "ip": "127.0.0.1",
                  "rfc": empresa.rfc, "tipoConsulta": "COMPLETA", "tipoReporte": "32D",
                  "usuario": empresa.rfc, "rfcCorto": empresa.rfc}
        if "ptsc32d" not in pagina.url:
            _ir(pagina, cfg.urls["32d"], cfg)
        texto = ""
        for intento in range(3):
            try:
                texto = pagina.evaluate(
                """async ([url, cuerpo]) => {
                    const r = await fetch(url, {method: "POST", credentials: "include",
                        headers: {"Accept": "application/json", "Content-Type": "application/json"},
                        body: JSON.stringify(cuerpo)});
                    return await r.text();
                }""", [cfg.urls["32d_pdf"], cuerpo])
            except Exception as exc:
                log.info("  Solicitud directa de 32-D falló: %s", str(exc).splitlines()[0][:120])
            if _pdf_de_json(texto.encode()):
                break
            pagina.wait_for_timeout(5000)
        datos = _pdf_de_json(texto.encode())
        if not datos:
            raise RuntimeError("El SAT no entregó el PDF de la Opinión 32-D.")
        return datos
    finally:
        captura.detener()


def obtener_documento(pagina, contexto, tipo: str, empresa: Empresa, contrasena: str, cfg: Config) -> bytes:
    if tipo == "csf":
        return obtener_csf(pagina, contexto, empresa, contrasena, cfg)
    return obtener_32d(pagina, contexto, empresa, contrasena, cfg)


# --------------------------------------------------------------------------
# Guardado y bitácora
# --------------------------------------------------------------------------
ETIQUETA = {"csf": "CSF", "32d": "32D"}


def nombre_archivo(formato: str, rfc: str, tipo: str, fecha: dt.date | None) -> str:
    """Nombre según config (por omisión 'AAAAMMDD DOC RFC', p. ej. '20270104 CSF REF050208FK8.pdf')."""
    texto = formato.format(fecha=fecha.strftime("%Y%m%d") if fecha else "VIGENTE",
                           doc=ETIQUETA[tipo], rfc=rfc)
    return re.sub(r'[<>:"/\\|?*]', "", texto).strip() + ".pdf"


def guardar_pdf(cfg: Config, empresa: Empresa, tipo: str, datos: bytes, hoy: dt.date) -> Path:
    carpeta = cfg.carpeta_salida / empresa.rfc / str(hoy.year)
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / nombre_archivo(cfg.formato_nombre, empresa.rfc, tipo, hoy)
    archivo.write_bytes(datos)
    vigente = cfg.carpeta_salida / empresa.rfc / nombre_archivo(cfg.formato_nombre, empresa.rfc, tipo, None)
    vigente.write_bytes(datos)
    return archivo


def cmd_renombrar(args) -> int:
    """Renombra los PDF ya descargados con el formato antiguo al formato actual."""
    cfg = cargar_config()
    viejo_fechado = re.compile(r"^(\d{4})-(\d{2})-(\d{2})_([A-ZÑ&0-9]{12,13})_(CSF|32D)\.pdf$", re.I)
    viejo_vigente = re.compile(r"^VIGENTE_([A-ZÑ&0-9]{12,13})_(CSF|32D)\.pdf$", re.I)
    tipo_de = {"CSF": "csf", "32D": "32d"}
    cambios = 0
    for pdf in sorted(cfg.carpeta_salida.rglob("*.pdf")):
        m = viejo_fechado.match(pdf.name)
        if m:
            fecha = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            nuevo = nombre_archivo(cfg.formato_nombre, m.group(4).upper(), tipo_de[m.group(5).upper()], fecha)
        else:
            m = viejo_vigente.match(pdf.name)
            if not m:
                continue
            nuevo = nombre_archivo(cfg.formato_nombre, m.group(1).upper(), tipo_de[m.group(2).upper()], None)
        destino = pdf.with_name(nuevo)
        if destino.exists():
            destino.unlink()
        pdf.rename(destino)
        cambios += 1
        print(f"  {pdf.name}  ->  {nuevo}")
    print(f"\n{cambios} archivo(s) renombrado(s).")
    return 0


def escribir_bitacora(cfg: Config, filas: list[dict]) -> None:
    cfg.carpeta_salida.mkdir(parents=True, exist_ok=True)
    ruta = cfg.carpeta_salida / "bitacora.csv"
    campos = ["fecha_hora", "rfc", "empresa", "documento", "resultado",
              "sentido", "fecha_emision", "archivo", "detalle"]
    nuevo = not ruta.exists()
    with ruta.open("a", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=campos)
        if nuevo:
            escritor.writeheader()
        escritor.writerows(filas)


def escribir_resumen(cfg: Config, filas: list[dict], alertas: list[str]) -> Path:
    lineas = [f"Resumen de descarga SAT — {dt.datetime.now():%Y-%m-%d %H:%M}", ""]
    for f in filas:
        extra = f" | {f['sentido']}" if f["sentido"] else ""
        lineas.append(f"[{f['resultado']}] {f['rfc']} {f['empresa']} — {f['documento']}{extra}"
                      f"{' | ' + f['detalle'] if f['detalle'] else ''}")
    if alertas:
        lineas += ["", "ALERTAS:"] + [f"  - {a}" for a in alertas]
    ruta = cfg.carpeta_salida / "ULTIMO_RESUMEN.txt"
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


# --------------------------------------------------------------------------
# Comandos
# --------------------------------------------------------------------------
def configurar_log(visible_consola: bool = True) -> None:
    CARPETA_LOGS.mkdir(exist_ok=True)
    formato = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S")
    archivo = logging.FileHandler(CARPETA_LOGS / f"{dt.date.today().isoformat()}.log", encoding="utf-8")
    archivo.setFormatter(formato)
    log.addHandler(archivo)
    if visible_consola and sys.stderr is not None:  # pythonw no tiene consola
        consola = logging.StreamHandler()
        consola.setFormatter(formato)
        log.addHandler(consola)
    log.setLevel(logging.INFO)


def pendientes_del_mes(cfg: Config, estado: dict, mes: str, rfcs: set[str] | None,
                       solo: str | None, forzar: bool) -> list[tuple[Empresa, list[str]]]:
    trabajo = []
    for empresa in cfg.empresas:
        if rfcs and empresa.rfc not in rfcs:
            continue
        hechos = estado.get(mes, {}).get(empresa.rfc, {})
        docs = [d for d in empresa.documentos
                if (not solo or d == solo) and (forzar or d not in hechos)]
        if docs:
            trabajo.append((empresa, docs))
    return trabajo


def cmd_ejecutar(args) -> int:
    cfg = cargar_config()
    hoy = dt.date.today()
    mes = hoy.strftime("%Y-%m")
    inicio = primer_dia_habil(hoy.year, hoy.month, cfg.dias_inhabiles_extra)
    if not (args.forzar or args.forzar_fecha) and hoy < inicio:
        log.info("Hoy %s es antes del primer día hábil (%s). Nada que hacer.", hoy, inicio)
        return 0

    estado = cargar_estado()
    rfcs = {r.upper() for r in args.rfc} if args.rfc else None
    trabajo = pendientes_del_mes(cfg, estado, mes, rfcs, args.solo, args.forzar)
    if not trabajo:
        log.info("Todo el mes %s ya está descargado. Nada que hacer.", mes)
        return 0

    from playwright.sync_api import sync_playwright

    filas, alertas, hubo_error = [], [], False
    with sync_playwright() as p:
        opciones = {"headless": not args.visible}
        ruta_chrome = os.environ.get("SAT_CHROMIUM")
        if ruta_chrome:
            opciones["executable_path"] = ruta_chrome
        navegador = p.chromium.launch(**opciones)
        for n, (empresa, docs) in enumerate(trabajo):
            if n:
                time.sleep(cfg.pausa_entre_empresas_seg)
            log.info("== %s (%s): %s", empresa.nombre, empresa.rfc, ", ".join(ETIQUETA[d] for d in docs))
            contrasena = obtener_contrasena(empresa.rfc)
            problema = None
            if not contrasena:
                problema = "Sin contraseña de e.firma guardada (use guardar-contrasena)."
            elif not (empresa.certificado.exists() and empresa.llave.exists()):
                problema = "No se encuentran los archivos .cer / .key."
            else:
                problema = validar_llave(empresa.certificado, empresa.llave, contrasena)
            if problema:
                hubo_error = True
                for d in docs:
                    filas.append(_fila(empresa, d, "ERROR", detalle=problema))
                log.error("  %s", problema)
                continue

            contexto = navegador.new_context(accept_downloads=True, locale="es-MX")
            pagina = contexto.new_page()
            for tipo in docs:
                ultimo_error = ""
                for intento in range(1, cfg.reintentos + 1):
                    try:
                        datos = obtener_documento(pagina, contexto, tipo, empresa, contrasena, cfg)
                        info = analizar_pdf(datos, empresa.rfc, tipo)
                        if not info["valido"]:
                            raise RuntimeError("PDF no válido: " + "; ".join(info["avisos"]))
                        archivo = guardar_pdf(cfg, empresa, tipo, datos, hoy)
                        estado.setdefault(mes, {}).setdefault(empresa.rfc, {})[tipo] = \
                            dt.datetime.now().isoformat(timespec="seconds")
                        guardar_estado(estado)
                        filas.append(_fila(empresa, tipo, "OK", info["sentido"], info["fecha_emision"],
                                           str(archivo), "; ".join(info["avisos"])))
                        log.info("  %s descargada -> %s %s", ETIQUETA[tipo], archivo, info["sentido"])
                        if tipo == "32d" and info["sentido"] == "NEGATIVO":
                            alertas.append(f"{empresa.rfc} {empresa.nombre}: OPINIÓN 32-D NEGATIVA. "
                                           "Revisar adeudos/omisiones en el portal del SAT.")
                        ultimo_error = ""
                        break
                    except Exception as exc:
                        ultimo_error = str(exc).splitlines()[0][:300]
                        log.warning("  Intento %d/%d de %s falló: %s", intento, cfg.reintentos,
                                    ETIQUETA[tipo], ultimo_error)
                        captura = CARPETA_LOGS / f"{dt.datetime.now():%Y%m%d_%H%M%S}_{empresa.rfc}_{tipo}.png"
                        try:
                            pagina.screenshot(path=str(captura), full_page=True)
                            log.info("  Captura de pantalla: %s", captura)
                        except Exception:
                            pass
                if ultimo_error:
                    hubo_error = True
                    filas.append(_fila(empresa, tipo, "ERROR", detalle=ultimo_error))
            contexto.close()
        navegador.close()

    for empresa, _ in trabajo:
        vence = vigencia_certificado(empresa.certificado)
        if vence and (vence.date() - hoy).days <= 45:
            alertas.append(f"{empresa.rfc}: la e.firma vence el {vence.date()}. Renovarla en el SAT.")

    escribir_bitacora(cfg, filas)
    resumen = escribir_resumen(cfg, filas, alertas)
    log.info("Resumen: %s", resumen)
    for a in alertas:
        log.warning("ALERTA: %s", a)
    if hubo_error:
        return 1
    return 2 if any("NEGATIVA" in a for a in alertas) else 0


def _fila(empresa: Empresa, tipo: str, resultado: str, sentido: str = "", fecha: str = "",
          archivo: str = "", detalle: str = "") -> dict:
    return {"fecha_hora": dt.datetime.now().isoformat(timespec="seconds"), "rfc": empresa.rfc,
            "empresa": empresa.nombre, "documento": ETIQUETA[tipo], "resultado": resultado,
            "sentido": sentido, "fecha_emision": fecha, "archivo": archivo, "detalle": detalle}


RFC_RE = re.compile(r"\b([A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3})\b")


def datos_certificado(ruta_cer: Path) -> dict | None:
    """Lee RFC, nombre, vigencia y tipo (FIEL o sello digital) de un .cer del SAT."""
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        datos = ruta_cer.read_bytes()
        try:
            cert = x509.load_der_x509_certificate(datos)
        except ValueError:
            cert = x509.load_pem_x509_certificate(datos)
    except Exception as exc:
        log.debug("No se pudo leer %s: %s", ruta_cer, exc)
        return None
    sujeto = cert.subject
    def valor(oid):
        attrs = sujeto.get_attributes_for_oid(oid)
        if not attrs:
            return ""
        v = attrs[0].value
        return v.decode("utf-8", "ignore") if isinstance(v, bytes) else str(v)
    from cryptography.x509.oid import ObjectIdentifier
    rfc_texto = valor(ObjectIdentifier("2.5.4.45")) or sujeto.rfc4514_string()
    m = RFC_RE.search(rfc_texto.upper())
    return {
        "rfc": m.group(1) if m else "",
        "nombre": valor(NameOID.COMMON_NAME) or valor(NameOID.ORGANIZATION_NAME),
        "vence": cert.not_valid_after_utc,
        "es_sello": bool(valor(NameOID.ORGANIZATIONAL_UNIT_NAME)),  # los CSD traen sucursal (OU)
        "llave_publica": cert.public_key(),
    }


def validar_llave(ruta_cer: Path, ruta_key: Path, contrasena: str) -> str | None:
    """Devuelve None si la contraseña abre el .key y corresponde al .cer; si no, el motivo."""
    try:
        from cryptography.hazmat.primitives import serialization
    except ImportError:
        return None
    try:
        datos = ruta_key.read_bytes()
        try:
            llave = serialization.load_der_private_key(datos, password=contrasena.encode())
        except ValueError:
            llave = serialization.load_pem_private_key(datos, password=contrasena.encode())
    except Exception:
        return "La contraseña no abre el archivo .key (contraseña incorrecta o archivo dañado)."
    info = datos_certificado(ruta_cer)
    if info and info["llave_publica"].public_numbers() != llave.public_key().public_numbers():
        return "El .key no corresponde a ese .cer (son de e.firmas distintas)."
    return None


def cmd_generar_config(args) -> int:
    carpeta = Path(args.carpeta).expanduser()
    if not carpeta.exists():
        print(f"No existe la carpeta {carpeta}")
        return 1
    hoy = dt.datetime.now(dt.timezone.utc)
    encontrados: dict[str, dict] = {}
    # Certificados con cualquier terminación (.cer, .crt, .pem o sin terminación).
    candidatos = sorted(f for f in carpeta.rglob("*") if f.is_file()
                        and f.suffix.lower() in {".cer", ".crt", ".pem", ""}
                        and f.stat().st_size < 20000)
    for cer in candidatos:
        info = datos_certificado(cer)
        if not info or not info["rfc"]:
            if cer.suffix.lower() in {".cer", ".crt"}:
                print(f"  (se omite, no es certificado del SAT legible) {cer}")
            continue
        if info["es_sello"]:
            print(f"  (se omite, es Certificado de Sello Digital, no e.firma) {cer}")
            continue
        if info["vence"] < hoy:
            print(f"  (se omite, e.firma VENCIDA el {info['vence'].date()}) {cer}")
            continue
        previo = encontrados.get(info["rfc"])
        if previo and previo["vence"] >= info["vence"]:
            continue
        llaves = sorted(cer.parent.glob("*.key"))
        if len(llaves) > 1:  # carpeta con varias e.firmas: emparejar por RFC en el nombre
            llaves = [k for k in llaves if info["rfc"] in k.name.upper()] or llaves
        preferidas = [k for k in llaves if "FIEL" in k.name.upper()] or llaves
        info.update(cer=cer, key=preferidas[0] if preferidas else None,
                    revisar=len(preferidas) != 1)
        encontrados[info["rfc"]] = info

    for key in sorted(carpeta.rglob("*.key")):
        m = re.search(r"(?<![A-Z0-9])([A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3})(?![A-Z0-9])", key.name.upper())
        if m and m.group(1) not in encontrados:
            print(f"  (AVISO: hay .key de {m.group(1)} pero no se encontró su certificado vigente) {key}")

    if not encontrados:
        print("No se encontró ninguna e.firma vigente.")
        return 1

    morales = sum(len(r) == 12 for r in encontrados)
    lineas = [
        "# Generado automáticamente con: sat_descargas.py generar-config",
        f"# {len(encontrados)} contribuyentes: {morales} personas morales, "
        f"{len(encontrados) - morales} personas físicas.",
        "",
        f"carpeta_salida = '{Path(args.salida).expanduser()}'",
        "",
        "dias_inhabiles_extra = []",
        "",
        "tiempo_espera_seg = 90",
        "reintentos = 2",
        "pausa_entre_empresas_seg = 5",
        "",
    ]
    for rfc, info in sorted(encontrados.items(), key=lambda x: (len(x[0]) != 12, x[0])):
        tipo = "Persona moral" if len(rfc) == 12 else "Persona física"
        nombre = info["nombre"].replace('"', "'")
        lineas += [
            f"# {tipo} — e.firma vigente hasta {info['vence'].date()}"
            + ("   <<< REVISAR: hay varios .key o ninguno en la carpeta" if info["revisar"] else ""),
            "[[empresas]]",
            f'rfc = "{rfc}"',
            f'nombre = "{nombre}"',
            f"certificado = '{info['cer']}'",
            f"llave = '{info['key'] or 'FALTA_ARCHIVO_KEY'}'",
            'documentos = ["csf", "32d"]',
            "",
        ]
    destino = ARCHIVO_CONFIG
    if destino.exists() and not args.sobrescribir:
        respaldo = destino.with_name(f"config_respaldo_{dt.datetime.now():%Y%m%d_%H%M%S}.toml")
        destino.rename(respaldo)
        print(f"Se respaldó la configuración anterior en {respaldo.name}")
    destino.write_text("\n".join(lineas), encoding="utf-8")

    print(f"\nSe encontraron {len(encontrados)} e.firmas vigentes "
          f"({morales} morales, {len(encontrados) - morales} físicas):\n")
    for rfc, info in sorted(encontrados.items(), key=lambda x: (len(x[0]) != 12, x[0])):
        marca = "  <<< REVISAR" if info["revisar"] else ""
        print(f"  {rfc:<13}  {info['nombre'][:45]:<45}  vence {info['vence'].date()}{marca}")
    print(f"\nConfiguración guardada en {destino}")
    return 0


def cmd_guardar_contrasena(args) -> int:
    import keyring
    empresas = {}
    if ARCHIVO_CONFIG.exists():
        empresas = {e.rfc: e for e in cargar_config().empresas}
    if args.rfc:
        rfcs = [args.rfc.upper()]
    else:
        rfcs = [r for r in empresas if args.todas or not obtener_contrasena(r)]
        if not rfcs:
            print("Todas las empresas ya tienen contraseña guardada. Use --todas para reescribirlas.")
            return 0
    errores = 0
    for rfc in rfcs:
        empresa = empresas.get(rfc)
        titulo = f"{rfc} — {empresa.nombre}" if empresa else rfc
        print(f"\n{titulo}")
        for _ in range(3):
            contrasena = getpass.getpass("  Contraseña de la e.firma (no se ve al escribir): ")
            if not contrasena:
                print("  Vacía; se omite este RFC.")
                break
            if empresa and empresa.certificado.exists() and empresa.llave.exists():
                problema = validar_llave(empresa.certificado, empresa.llave, contrasena)
                if problema:
                    print(f"  ✗ {problema} Intente de nuevo.")
                    continue
                print("  ✓ Contraseña correcta: abre el .key y coincide con el .cer.")
            else:
                if getpass.getpass("  Confírmela: ") != contrasena:
                    print("  No coinciden. Intente de nuevo.")
                    continue
            keyring.set_password(SERVICIO_KEYRING, rfc, contrasena)
            print("  Guardada en el Administrador de credenciales.")
            break
        else:
            errores += 1
            print("  No se guardó después de 3 intentos.")
    return 1 if errores else 0


def cmd_verificar(args) -> int:
    cfg = cargar_config()
    hoy = dt.date.today()
    print(f"Carpeta de salida: {cfg.carpeta_salida}")
    print(f"Primer día hábil de este mes: {primer_dia_habil(hoy.year, hoy.month, cfg.dias_inhabiles_extra)}")
    errores = 0
    for e in cfg.empresas:
        print(f"\n{e.rfc} — {e.nombre}  (documentos: {', '.join(ETIQUETA[d] for d in e.documentos)})")
        for etiqueta, ruta in (("  .cer", e.certificado), ("  .key", e.llave)):
            ok = ruta.exists()
            errores += not ok
            print(f"{etiqueta}: {'OK' if ok else 'NO EXISTE'}  {ruta}")
        contrasena = obtener_contrasena(e.rfc)
        if not contrasena:
            errores += 1
            print("  contraseña guardada: FALTA (use guardar-contrasena)")
        elif e.certificado.exists() and e.llave.exists():
            problema = validar_llave(e.certificado, e.llave, contrasena)
            errores += bool(problema)
            print(f"  contraseña guardada: {'OK (abre el .key)' if not problema else 'ERROR: ' + problema}")
        else:
            print("  contraseña guardada: OK")
        vence = vigencia_certificado(e.certificado) if e.certificado.exists() else None
        if vence:
            dias = (vence.date() - hoy).days
            aviso = "  <-- RENOVAR PRONTO" if dias <= 45 else ""
            print(f"  e.firma vigente hasta: {vence.date()} ({dias} días){aviso}")
    print("\nTodo listo." if not errores else f"\n{errores} problema(s) por corregir.")
    return 1 if errores else 0


def cmd_calendario(args) -> int:
    extras = []
    if ARCHIVO_CONFIG.exists():
        extras = cargar_config().dias_inhabiles_extra
    anio = args.anio or dt.date.today().year
    for mes in range(1, 13):
        print(primer_dia_habil(anio, mes, extras).strftime("%Y-%m-%d (%a)"))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Descarga mensual de CSF y 32-D del SAT con e.firma.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("ejecutar", help="Descarga lo pendiente del mes (modo programado).")
    p.add_argument("--forzar", action="store_true", help="Ignora calendario y vuelve a descargar.")
    p.add_argument("--forzar-fecha", action="store_true",
                   help="Ignora el calendario pero solo descarga lo pendiente del mes.")
    p.add_argument("--visible", action="store_true", help="Muestra el navegador (para calibrar).")
    p.add_argument("--rfc", nargs="+", help="Solo estos RFC.")
    p.add_argument("--solo", choices=list(DOCUMENTOS), help="Solo un tipo de documento.")
    p.set_defaults(func=cmd_ejecutar)

    p = sub.add_parser("generar-config", help="Crea config.toml leyendo una carpeta con e.firmas.")
    p.add_argument("carpeta", help=r"Carpeta con las e.firmas, p. ej. C:\Firmas")
    p.add_argument("--salida", default=str(Path.home() / "Documents" / "Constancias SAT"),
                   help="Carpeta donde se guardarán los PDF.")
    p.add_argument("--sobrescribir", action="store_true", help="No respaldar el config.toml anterior.")
    p.set_defaults(func=cmd_generar_config)

    p = sub.add_parser("guardar-contrasena",
                       help="Guarda (y comprueba) contraseñas de e.firma. Sin RFC: todas las que falten.")
    p.add_argument("rfc", nargs="?")
    p.add_argument("--todas", action="store_true", help="Pedir de nuevo todas, aunque ya existan.")
    p.set_defaults(func=cmd_guardar_contrasena)

    p = sub.add_parser("verificar", help="Revisa configuración, archivos, contraseñas y vigencias.")
    p.set_defaults(func=cmd_verificar)

    p = sub.add_parser("renombrar", help="Renombra PDF ya descargados al formato de nombre actual.")
    p.set_defaults(func=cmd_renombrar)

    p = sub.add_parser("calendario", help="Muestra el primer día hábil de cada mes.")
    p.add_argument("--anio", type=int)
    p.set_defaults(func=cmd_calendario)

    args = parser.parse_args(argv)
    if args.comando == "ejecutar":
        configurar_log()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
