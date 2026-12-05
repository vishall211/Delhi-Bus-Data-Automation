#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this script with sudo."
  exit 1
fi

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
INSTALL_DIR="/opt/delhi-bus-data"
ENV_FILE="/etc/delhi-bus-collector.env"
SERVICE_USER="delhibus"

timedatectl set-timezone Asia/Kolkata

if ! id "${SERVICE_USER}" >/dev/null 2>&1; then
  useradd --system --home-dir "${INSTALL_DIR}" --create-home \
    --shell /usr/sbin/nologin "${SERVICE_USER}"
fi

install -d -o "${SERVICE_USER}" -g "${SERVICE_USER}" "${INSTALL_DIR}"
rm -rf "${INSTALL_DIR}/Collector" "${INSTALL_DIR}/Compiler" \
  "${INSTALL_DIR}/requirements.txt"
cp -a "${PROJECT_DIR}/Collector" "${PROJECT_DIR}/Compiler" \
  "${PROJECT_DIR}/requirements.txt" "${INSTALL_DIR}/"
install -d -o "${SERVICE_USER}" -g "${SERVICE_USER}" "${INSTALL_DIR}/data"
chown -R "${SERVICE_USER}:${SERVICE_USER}" "${INSTALL_DIR}"

apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv python3-pip
python3 -m venv "${INSTALL_DIR}/.venv"
"${INSTALL_DIR}/.venv/bin/pip" install --disable-pip-version-check \
  -r "${INSTALL_DIR}/requirements.txt"

if [[ ! -f "${ENV_FILE}" ]]; then
  cat >"${ENV_FILE}" <<'EOF'
DELHI_API_KEY=
HF_TOKEN=
HF_DATASET_REPO=Vishall211/Delhi_Bus_GTFS-RT_Position
EOF
  chmod 600 "${ENV_FILE}"
fi
chmod 600 "${ENV_FILE}"

install -m 644 "${PROJECT_DIR}/deploy/oracle/systemd/collector.service" \
  /etc/systemd/system/delhi-bus-collector.service
install -m 644 "${PROJECT_DIR}/deploy/oracle/systemd/collector.timer" \
  /etc/systemd/system/delhi-bus-collector.timer
install -m 644 "${PROJECT_DIR}/deploy/oracle/systemd/publisher.service" \
  /etc/systemd/system/delhi-bus-publisher.service
install -m 644 "${PROJECT_DIR}/deploy/oracle/systemd/publisher.timer" \
  /etc/systemd/system/delhi-bus-publisher.timer
systemctl daemon-reload

if ! grep -Eq '^DELHI_API_KEY=.+$' "${ENV_FILE}" || \
   ! grep -Eq '^HF_TOKEN=.+$' "${ENV_FILE}"; then
  echo "Installed the software. Add DELHI_API_KEY and HF_TOKEN to ${ENV_FILE}, then run this script again."
  exit 0
fi

systemctl enable --now delhi-bus-collector.timer delhi-bus-publisher.timer
echo "Collection runs every five minutes. Completed days publish every ten minutes."
