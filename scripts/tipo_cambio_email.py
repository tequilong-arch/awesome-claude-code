#!/usr/bin/env python3
"""
Tipo de cambio diario - Top Motors
Obtiene el tipo de cambio de cuantoestaeldolar.pe y envía correo diario.
"""

import os
import re
import smtplib
import sys
import logging
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests
from bs4 import BeautifulSoup

# ── Configuración ──────────────────────────────────────────────────────────────
GMAIL_USER     = os.environ.get("GMAIL_USER", "")       # tu cuenta Gmail
GMAIL_PASSWORD = os.environ.get("GMAIL_PASSWORD", "")   # App Password de Gmail

DESTINATARIOS = [
    "giancarlo@topmotors.pe",
    "enrique@topmotors.pe",
    "mguerrero@topmotors.pe",
    "gchiappori@topmotors.pe",
    "kquispe@topmotors.pe",
    "dpovis@topmotors.pe",
    "aproleon@topmotors.pe",
    "ymaldonado@topmotors.pe",
    "mbazan@topmotors.pe",
    "bolivares@topmotors.pe",
    "gpacherre@topmotors.pe",
    "cdiaz@topmotors.pe",
    "evicente@topmotors.pe",
    "ehernandez@topmotors.pe",
    "jreategui@topmotors.pe",
    "brequejo@topmotors.pe",
    "Kliviapoma@topmotors.pe",
    "ljulca@topmotors.pe",
    "daviles@topmotors.pe",
]

URL = "https://cuantoestaeldolar.pe/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "es-PE,es;q=0.9,en;q=0.8",
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/tmp/tipo_cambio.log"),
    ],
)
log = logging.getLogger(__name__)


# ── Scraping ───────────────────────────────────────────────────────────────────

def obtener_tipo_cambio() -> tuple[float, float]:
    """Retorna (compra, venta) desde cuantoestaeldolar.pe."""
    resp = requests.get(URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    compra = _extraer_valor(soup, "compra")
    venta  = _extraer_valor(soup, "venta")

    if compra is None or venta is None:
        raise ValueError(
            f"No se pudo extraer el tipo de cambio. compra={compra} venta={venta}"
        )

    log.info("Tipo de cambio obtenido: compra=%.4f  venta=%.4f", compra, venta)
    return compra, venta


def _extraer_valor(soup: BeautifulSoup, tipo: str) -> float | None:
    """
    Busca el valor numérico asociado a 'compra' o 'venta' en el HTML.
    Prueba varias estrategias para ser robusto ante cambios en el diseño.
    """
    # Estrategia 1: elemento cuyo texto contiene 'compra' / 'venta' cercano a un número
    for tag in soup.find_all(string=re.compile(tipo, re.I)):
        parent = tag.parent
        for candidate in [parent, parent.parent, parent.parent.parent if parent.parent else None]:
            if candidate is None:
                continue
            text = candidate.get_text(separator=" ")
            match = re.search(r"\b([3-5]\.\d{3,4})\b", text)
            if match:
                return float(match.group(1))

    # Estrategia 2: atributos de clase / id que contengan el tipo
    for tag in soup.find_all(class_=re.compile(tipo, re.I)):
        text = tag.get_text(separator=" ")
        match = re.search(r"\b([3-5]\.\d{3,4})\b", text)
        if match:
            return float(match.group(1))

    # Estrategia 3: buscar todos los números PEN del documento en orden
    # (primera ocurrencia = compra, segunda = venta en la mayoría de sitios)
    all_prices = re.findall(r"\b([3-5]\.\d{3,4})\b", soup.get_text())
    unique_prices = list(dict.fromkeys(all_prices))  # preserva orden, quita dupes
    if len(unique_prices) >= 2:
        if tipo == "compra":
            return float(unique_prices[0])
        if tipo == "venta":
            return float(unique_prices[1])

    return None


# ── Cálculo TM ─────────────────────────────────────────────────────────────────

def calcular_tc_tm(venta: float) -> float:
    """TC Comercial TM = venta + 20 % de venta (siempre > venta)."""
    tm = round(venta * 1.20, 4)
    return tm


# ── Email ──────────────────────────────────────────────────────────────────────

def construir_cuerpo(compra: float, venta: float, tm: float, fecha: str) -> tuple[str, str]:
    """Retorna (asunto, body_html)."""
    asunto = f"Tipo de Cambio del Día – {fecha}"

    html = f"""
    <html>
    <head>
      <style>
        body  {{ font-family: Arial, sans-serif; color: #333; }}
        h2    {{ color: #1a3c5e; }}
        table {{ border-collapse: collapse; width: 100%; max-width: 420px; }}
        th    {{ background-color: #1a3c5e; color: #fff; padding: 10px 16px; text-align: left; }}
        td    {{ padding: 10px 16px; border-bottom: 1px solid #ddd; }}
        .tm   {{ background-color: #fff3cd; font-weight: bold; }}
        .footer {{ font-size: 11px; color: #888; margin-top: 24px; }}
      </style>
    </head>
    <body>
      <h2>Tipo de Cambio – {fecha}</h2>
      <p>Buenos días,<br>A continuación el tipo de cambio del dólar para hoy:</p>

      <table>
        <tr><th>Concepto</th><th>S/. por USD</th></tr>
        <tr><td>Compra</td><td>{compra:.4f}</td></tr>
        <tr><td>Venta</td><td>{venta:.4f}</td></tr>
        <tr class="tm">
          <td>TC Comercial TM</td>
          <td>{tm:.4f}</td>
        </tr>
      </table>

      <p style="margin-top:16px; font-size:13px;">
        <strong>TC Comercial TM</strong> = Tipo de cambio venta + 20&nbsp;%
      </p>

      <p class="footer">
        Fuente: <a href="https://cuantoestaeldolar.pe/">cuantoestaeldolar.pe</a>
        &nbsp;|&nbsp; Mensaje automático generado el {fecha}
      </p>
    </body>
    </html>
    """
    return asunto, html


def enviar_correo(compra: float, venta: float, tm: float) -> None:
    fecha = datetime.now().strftime("%d/%m/%Y")
    asunto, html = construir_cuerpo(compra, venta, tm, fecha)

    if not GMAIL_USER or not GMAIL_PASSWORD:
        raise EnvironmentError(
            "Variables de entorno GMAIL_USER y GMAIL_PASSWORD no configuradas."
        )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = asunto
    msg["From"]    = GMAIL_USER
    msg["To"]      = ", ".join(DESTINATARIOS)
    msg.attach(MIMEText(html, "html", "utf-8"))

    log.info("Conectando a Gmail SMTP…")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_PASSWORD)
        server.sendmail(GMAIL_USER, DESTINATARIOS, msg.as_string())
        log.info("Correo enviado a %d destinatarios.", len(DESTINATARIOS))


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    log.info("=== Inicio envío tipo de cambio ===")
    try:
        compra, venta = obtener_tipo_cambio()
        tm = calcular_tc_tm(venta)
        log.info("TC Comercial TM calculado: %.4f", tm)
        enviar_correo(compra, venta, tm)
        log.info("=== Proceso completado exitosamente ===")
    except Exception as exc:
        log.error("ERROR: %s", exc, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
