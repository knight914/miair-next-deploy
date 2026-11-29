#!/bin/sh
# New deployment only. Never stop or overwrite an existing installation.
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -s)" != Linux ]; then
  echo 'Linux Docker host required.' >&2; exit 1
fi
for cmd in docker git python3 patch; do
  command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd" >&2; exit 1; }
done
docker info >/dev/null
docker compose version >/dev/null
if [ -e data ]; then
  echo 'Existing data directory: refusing automatic deployment. Read maintenance guide.' >&2; exit 1
fi
# Fail closed: do not touch an existing MiAir instance, including a stopped one.
existing=$(docker ps -a --format '{{.Names}} {{.Image}}')
if printf '%s\n' "$existing" | python3 -c 'import sys; sys.exit(0 if "miair" in sys.stdin.read().lower() else 1)'; then
  echo 'Existing MiAir container detected: inspect manually; nothing changed.' >&2; exit 1
fi
[ -f .env ] || cp .env.example .env
# Validate port and localhost availability. This test cannot eliminate bind races.
python3 - <<'PY'
import pathlib,socket
port=8300
for line in pathlib.Path('.env').read_text().splitlines():
    if line.strip().startswith('MIAIR_WEB_PORT='):
        port=int(line.split('=',1)[1].strip().strip('\"\x27') or '8300')
if not 1 <= port <= 65535:
    raise SystemExit('Invalid web port')
s=socket.socket()
try:
    s.bind(('0.0.0.0',port))
except OSError:
    raise SystemExit('Web port unavailable: inspect existing services; do not stop them blindly')
finally:
    s.close()
print('Web port preflight OK:',port)
PY
if [ -d .build/upstream ]; then
  python3 scripts/verify.py after
else
  ./scripts/prepare.sh
fi
docker compose config --quiet
docker compose build --pull
docker compose up -d
docker compose ps
printf '\nContainer started. Check health, then open http://<YOUR-LAN-IP>:<WEB-PORT>.\nCreate your own admin, log into Xiaomi privately, and verify audible playback.\nStartup status is NOT an audio acceptance test.\n'
