#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv --system-site-packages .venv
.venv/bin/pip install --no-cache-dir -r requirements.txt
npm ci --cache /tmp/aff-studio-npm-cache
npm run build
command -v ffmpeg >/dev/null
command -v ffprobe >/dev/null
