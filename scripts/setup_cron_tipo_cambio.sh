#!/usr/bin/env bash
# Instala el cron job que ejecuta tipo_cambio_email.py todos los días a las 7 AM (hora Peru).
# Ejecutar UNA SOLA VEZ como el usuario que correrá el cron.
# Uso: bash setup_cron_tipo_cambio.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/.env.tipo_cambio"
PYTHON="$(which python3)"
SCRIPT="$SCRIPT_DIR/tipo_cambio_email.py"

# Verificar que exista el .env
if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: No se encontró $ENV_FILE"
  echo "Copia .env.tipo_cambio.example a .env.tipo_cambio y completa las credenciales."
  exit 1
fi

# Construir la línea de cron
# Zona horaria Peru = America/Lima (UTC-5, sin horario de verano)
CRON_LINE="0 7 * * * TZ=America/Lima set -a && . $ENV_FILE && set +a && $PYTHON $SCRIPT >> /tmp/tipo_cambio_cron.log 2>&1"

# Agregar solo si no existe ya
(crontab -l 2>/dev/null | grep -F "$SCRIPT" || true; echo "$CRON_LINE") | sort -u | crontab -

echo "✔ Cron job instalado:"
crontab -l | grep tipo_cambio
echo ""
echo "Puedes probarlo manualmente con:"
echo "  TZ=America/Lima . $ENV_FILE && $PYTHON $SCRIPT"
