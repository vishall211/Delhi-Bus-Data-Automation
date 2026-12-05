#!/usr/bin/env bash
set -euo pipefail

read -r -p "VM SSH target (ubuntu@VM_PUBLIC_IP): " SSH_TARGET
read -r -p "Path to the VM private key: " SSH_KEY

if [[ ! -f "${SSH_KEY}" ]]; then
  echo "SSH key file not found: ${SSH_KEY}" >&2
  exit 1
fi

SSH_KEY_COPY="$(mktemp)"
chmod 600 "${SSH_KEY_COPY}"
cp "${SSH_KEY}" "${SSH_KEY_COPY}"

if ! ssh -i "${SSH_KEY_COPY}" -o BatchMode=yes -o ConnectTimeout=10 \
  "${SSH_TARGET}" true; then
  echo "SSH connection failed. Check the address, key, and VM network rules." >&2
  exit 1
fi

read -r -s -p "New Delhi API key: " DELHI_API_KEY
printf '\n'
read -r -s -p "Hugging Face write token: " HF_TOKEN
printf '\n'

if [[ -z "${DELHI_API_KEY}" || -z "${HF_TOKEN}" ]]; then
  echo "Both values are required." >&2
  exit 1
fi

TEMP_ENV="$(mktemp)"
trap 'rm -f "${TEMP_ENV}" "${SSH_KEY_COPY}"; unset DELHI_API_KEY HF_TOKEN' EXIT
chmod 600 "${TEMP_ENV}"
printf 'DELHI_API_KEY=%s\nHF_TOKEN=%s\nHF_DATASET_REPO=Vishall211/Delhi_Bus_GTFS-RT_Position\n' \
  "${DELHI_API_KEY}" "${HF_TOKEN}" >"${TEMP_ENV}"

ssh -i "${SSH_KEY_COPY}" "${SSH_TARGET}" \
  'sudo -n tee /etc/delhi-bus-collector.env >/dev/null && sudo -n chmod 600 /etc/delhi-bus-collector.env && sudo -n chown root:root /etc/delhi-bus-collector.env && sudo -n systemctl enable --now delhi-bus-collector.timer delhi-bus-publisher.timer' \
  <"${TEMP_ENV}"

unset DELHI_API_KEY HF_TOKEN
rm -f "${TEMP_ENV}"
echo "Credentials installed. The collector and publisher timers are enabled."
