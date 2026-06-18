#!/usr/bin/env bash
# pySDFlasher — skrypt instalacyjny
# Uruchom: chmod +x install.sh && sudo ./install.sh

set -euo pipefail

INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="sd-writer"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
IMAGE_DIR="/srv/images"
PORT=8080

echo "╔══════════════════════════════════════╗"
echo "║       pySDFlasher — instalacja       ║"
echo "╚══════════════════════════════════════╝"
echo ""

# ── Sprawdź uprawnienia ──────────────────────────────────────────────────
if [[ "$EUID" -ne 0 ]]; then
  echo "BŁĄD: Uruchom skrypt jako root: sudo ./install.sh"
  exit 1
fi

# ── Zależności systemowe ─────────────────────────────────────────────────
echo "[1/5] Instalacja zależności systemowych..."
apt-get update -q
apt-get install -y python3 python3-venv util-linux xz-utils unzip

# ── Katalog obrazów ──────────────────────────────────────────────────────
echo "[2/5] Tworzenie katalogu obrazów: ${IMAGE_DIR}"
mkdir -p "${IMAGE_DIR}"

# ── Środowisko Pythona ───────────────────────────────────────────────────
echo "[3/5] Konfiguracja środowiska Python..."
python3 -m venv "${INSTALL_DIR}/.venv"
"${INSTALL_DIR}/.venv/bin/pip" install -q --upgrade pip
"${INSTALL_DIR}/.venv/bin/pip" install -q -r "${INSTALL_DIR}/requirements.txt"

# ── Usługa systemd ───────────────────────────────────────────────────────
echo "[4/5] Instalacja usługi systemd..."
cat > "${SERVICE_FILE}" <<EOF
[Unit]
Description=pySDFlasher — webowy program do nagrywania kart SD
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=${INSTALL_DIR}
ExecStart=${INSTALL_DIR}/.venv/bin/uvicorn app:app --host 0.0.0.0 --port ${PORT}
Restart=on-failure
RestartSec=5s
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now "${SERVICE_NAME}"

# ── Podsumowanie ─────────────────────────────────────────────────────────
echo "[5/5] Gotowe!"
echo ""
IP=$(hostname -I | awk '{print $1}')
echo "  Adres aplikacji : http://${IP}:${PORT}"
echo "  Katalog obrazów : ${IMAGE_DIR}"
echo "  Status usługi   : systemctl status ${SERVICE_NAME}"
echo ""
echo "Skopiuj pliki .img / .img.xz / .zip do ${IMAGE_DIR} i otwórz adres w przeglądarce."
