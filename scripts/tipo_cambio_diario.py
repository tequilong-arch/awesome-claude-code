#!/usr/bin/env python3
"""
Tipo de Cambio Diario – Top Motors
Fetches USD/PEN rates from cuantoestaeldolar.pe and sends email to recipients.
Run daily at 7 AM via cron.
"""

import os
import re
import smtplib
import datetime
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GMAIL_USER = os.environ.get("GMAIL_USER", "tequilong@gmail.com")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

RECIPIENTS = [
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

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-PE,es;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ---------------------------------------------------------------------------
# Exchange rate fetching
# ---------------------------------------------------------------------------

def _parse_rate(text):
    """Extract a float like 3.7250 from a string."""
    m = re.search(r'\b3[.,]\d{2,4}\b', text)
    if m:
        return float(m.group().replace(",", "."))
    return None


def fetch_from_cuantoestaeldolar():
    """Primary source: cuantoestaeldolar.pe"""
    url = "https://cuantoestaeldolar.pe/"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "lxml")
    text = soup.get_text(" ")

    compra = venta = None

    # Strategy 1: look for elements that contain "compra" / "venta" nearby
    for tag in soup.find_all(True):
        tag_text = tag.get_text(" ").lower().strip()
        if "compra" in tag_text and compra is None:
            compra = _parse_rate(tag_text)
        if "venta" in tag_text and venta is None:
            venta = _parse_rate(tag_text)
        if compra and venta:
            break

    # Strategy 2: collect all rate-shaped numbers and pick lowest/highest
    if not (compra and venta):
        rates = sorted(set(float(m) for m in re.findall(r'\b3\.\d{3,4}\b', text)))
        if len(rates) >= 2:
            compra = rates[0]
            venta = rates[-1]

    return compra, venta


def fetch_from_sbs_api():
    """Fallback: unofficial wrapper of SBS official data."""
    url = "https://api.apis.net.pe/v2/sunat/tipo-cambio"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    data = r.json()
    compra = float(data.get("compra", 0))
    venta = float(data.get("venta", 0))
    if compra and venta:
        return compra, venta
    return None, None


def fetch_exchange_rates():
    """Try primary source, fall back to SBS API."""
    try:
        compra, venta = fetch_from_cuantoestaeldolar()
        if compra and venta:
            print(f"  Fuente: cuantoestaeldolar.pe")
            return compra, venta
    except Exception as e:
        print(f"  cuantoestaeldolar.pe falló: {e}")

    try:
        compra, venta = fetch_from_sbs_api()
        if compra and venta:
            print(f"  Fuente: api.apis.net.pe (SBS)")
            return compra, venta
    except Exception as e:
        print(f"  SBS API falló: {e}")

    return None, None


# ---------------------------------------------------------------------------
# TC Comercial TM calculation
# ---------------------------------------------------------------------------

def calculate_tm(venta: float) -> float:
    """TC Comercial TM = venta + 20% de venta = venta * 1.20"""
    return round(venta * 1.20, 4)


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

def build_email(compra: float, venta: float, tm: float) -> MIMEMultipart:
    today = datetime.date.today()
    date_str = today.strftime("%d/%m/%Y")
    subject = f"Tipo de Cambio del Día – {date_str}"

    plain = (
        f"Buenos días,\n\n"
        f"A continuación el tipo de cambio del dólar para hoy:\n\n"
        f"{'Concepto':<22} {'S/. por USD':>12}\n"
        f"{'-'*36}\n"
        f"{'Compra':<22} {compra:>12.4f}\n"
        f"{'Venta':<22} {venta:>12.4f}\n"
        f"{'TC Comercial TM':<22} {tm:>12.4f}\n\n"
        f"TC Comercial TM = Tipo de cambio de venta + 20%\n"
        f"Fuente: cuantoestaeldolar.pe\n"
    )

    html = f"""\
<html>
<body style="font-family:Arial,sans-serif;color:#333;font-size:14px;">
  <p>Buenos días,</p>
  <p>A continuación el tipo de cambio del dólar para hoy <strong>({date_str})</strong>:</p>
  <table border="1" cellpadding="10" cellspacing="0"
         style="border-collapse:collapse;min-width:320px;border-color:#ccc;">
    <thead>
      <tr style="background-color:#0070C0;color:#fff;">
        <th style="text-align:left;">Concepto</th>
        <th style="text-align:right;">S/. por USD</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>Compra</td>
        <td style="text-align:right;">{compra:.4f}</td>
      </tr>
      <tr>
        <td>Venta</td>
        <td style="text-align:right;">{venta:.4f}</td>
      </tr>
      <tr style="background-color:#E2EFDA;font-weight:bold;">
        <td>TC Comercial TM</td>
        <td style="text-align:right;">{tm:.4f}</td>
      </tr>
    </tbody>
  </table>
  <p style="font-size:11px;color:#888;margin-top:16px;">
    TC Comercial TM = Tipo de cambio de venta + 20%<br>
    Fuente: <a href="https://cuantoestaeldolar.pe/">cuantoestaeldolar.pe</a>
  </p>
</body>
</html>"""

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = ", ".join(RECIPIENTS)
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    return msg


def send_email(msg: MIMEMultipart):
    if not GMAIL_APP_PASSWORD:
        raise ValueError(
            "GMAIL_APP_PASSWORD no configurado. "
            "Configúralo en /home/user/awesome-claude-code/.env"
        )
    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.ehlo()
        server.starttls()
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, RECIPIENTS, msg.as_string())


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    today = datetime.date.today().strftime("%d/%m/%Y")
    print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Tipo de Cambio – {today}")

    print("  Obteniendo tipo de cambio...")
    compra, venta = fetch_exchange_rates()

    if not compra or not venta:
        print("ERROR: No se pudo obtener el tipo de cambio.", file=sys.stderr)
        sys.exit(1)

    tm = calculate_tm(venta)

    print(f"  Compra:          S/. {compra:.4f}")
    print(f"  Venta:           S/. {venta:.4f}")
    print(f"  TC Comercial TM: S/. {tm:.4f}")

    # Sanity check: TM must be above venta
    assert tm > venta, f"TM ({tm}) debe ser mayor que Venta ({venta})"

    print(f"  Enviando correo a {len(RECIPIENTS)} destinatarios...")
    msg = build_email(compra, venta, tm)
    send_email(msg)
    print("  ¡Correo enviado exitosamente!")


if __name__ == "__main__":
    # Load .env if python-dotenv is available
    try:
        from dotenv import load_dotenv
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        load_dotenv(env_path)
    except ImportError:
        pass
    main()
