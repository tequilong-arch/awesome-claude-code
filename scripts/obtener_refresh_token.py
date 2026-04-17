#!/usr/bin/env python3
"""
Ejecutar UNA SOLA VEZ para obtener el refresh_token de Gmail API.
Requiere: pip3 install google-auth-oauthlib
"""

import json
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

print("Ingresa la ruta al archivo JSON descargado de Google Cloud Console:")
json_path = input("> ").strip()

flow = InstalledAppFlow.from_client_secrets_file(json_path, SCOPES)
creds = flow.run_local_server(port=0)

print("\n=== Copia estos valores en tu .env.tipo_cambio ===")
print(f"GMAIL_CLIENT_ID={creds.client_id}")
print(f"GMAIL_CLIENT_SECRET={creds.client_secret}")
print(f"GMAIL_REFRESH_TOKEN={creds.refresh_token}")
print(f"GMAIL_FROM=TU_CORREO@gmail.com")
