#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"

for tool in make node npm; do
    command -v "$tool" >/dev/null || { printf 'Install %s and run this script again.\n' "$tool" >&2; exit 1; }
done
if ! command -v uv >/dev/null && ! command -v python3.13 >/dev/null; then
    printf 'Install uv or Python 3.13 and run this script again.\n' >&2
    exit 1
fi

venv=.venv-vision
make VENV="$venv" PYTHON=python3.13 UV_PYTHON=3.13 setup vision

"$venv/bin/python" - <<'PY'
import socket

from dotenv import load_dotenv

load_dotenv(".env")

from vericlaim.config import IMAGE_YOLO_WEIGHTS

for port in (8000, 5173):
    try:
        connection = socket.create_connection(("localhost", port), timeout=1)
    except ConnectionRefusedError:
        continue
    with connection:
        raise SystemExit(f"Port {port} is already in use. Stop the old server and run this script again.")

if not IMAGE_YOLO_WEIGHTS.is_file():
    raise SystemExit("YOLO weights are missing. Place the team's best_new.pt in models/ or set IMAGE_YOLO_WEIGHTS.")

from ultralytics import YOLO

YOLO(str(IMAGE_YOLO_WEIGHTS))
print(f"YOLO ready ({IMAGE_YOLO_WEIGHTS.name}).")
PY

exec make VENV="$venv" PYTHON=python3.13 UV_PYTHON=3.13 run
