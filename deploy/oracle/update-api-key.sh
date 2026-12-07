#!/usr/bin/env bash
set -euo pipefail

read -r -p "VM SSH target (ubuntu@VM_PUBLIC_IP): " SSH_TARGET
read -r -p "Path to the VM private key: " SSH_KEY

if [[ ! -f "${SSH_KEY}" ]]; then
  echo "SSH key file not found: ${SSH_KEY}" >&2
  exit 1
fi

SSH_KEY_COPY="$(mktemp)"
API_KEY_FILE="$(mktemp)"
trap 'rm -f "${SSH_KEY_COPY}" "${API_KEY_FILE}"; unset DELHI_API_KEY' EXIT
chmod 600 "${SSH_KEY_COPY}" "${API_KEY_FILE}"
cp "${SSH_KEY}" "${SSH_KEY_COPY}"

if ! ssh -i "${SSH_KEY_COPY}" -o BatchMode=yes -o ConnectTimeout=10 \
  "${SSH_TARGET}" true; then
  echo "SSH connection failed. Check the address, key, and VM network rules." >&2
  exit 1
fi

read -r -s -p "New Delhi API key: " DELHI_API_KEY
printf '\n'
if [[ -z "${DELHI_API_KEY}" ]]; then
  echo "The API key is required." >&2
  exit 1
fi
printf '%s' "${DELHI_API_KEY}" >"${API_KEY_FILE}"

ssh -i "${SSH_KEY_COPY}" "${SSH_TARGET}" \
  'sudo -n python3 -c '\''import os, pathlib, sys, tempfile
path = pathlib.Path("/etc/delhi-bus-collector.env")
key = sys.stdin.buffer.read()
if not key or b"\n" in key or b"\r" in key:
    raise SystemExit("Invalid API key input.")
lines = path.read_bytes().splitlines()
if not any(line.startswith(b"HF_TOKEN=") and len(line) > len(b"HF_TOKEN=") for line in lines):
    raise SystemExit("Hugging Face token is missing; the existing file was not changed.")
if not any(line.startswith(b"DELHI_API_KEY=") for line in lines):
    raise SystemExit("Delhi API key field is missing; the existing file was not changed.")
updated = [b"DELHI_API_KEY=" + key if line.startswith(b"DELHI_API_KEY=") else line for line in lines]
fd, temporary = tempfile.mkstemp(prefix=".delhi-bus-", dir=str(path.parent))
try:
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(b"\n".join(updated) + b"\n")
    os.chown(temporary, 0, 0)
    os.replace(temporary, path)
finally:
    if os.path.exists(temporary):
        os.unlink(temporary)
'\'' && sudo -n systemctl enable --now delhi-bus-collector.timer delhi-bus-publisher.timer' \
  <"${API_KEY_FILE}"

unset DELHI_API_KEY
rm -f "${API_KEY_FILE}"
echo "API key updated. Both timers are enabled."
