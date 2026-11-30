#!/usr/bin/env bash
# Serves the project notebooks (with their saved outputs) at http://localhost:8888 (local only, no password).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PY:-/root/venv/bin/python}"
mkdir -p "$ROOT/runtime/logs"
# Let the Project Hub (http://localhost:8000) show JupyterLab inside its page
cat > "$ROOT/runtime/jupyter_hub_config.py" <<'PY'
c.ServerApp.tornado_settings = {"headers": {"Content-Security-Policy":
    "frame-ancestors 'self' http://localhost:8000 http://127.0.0.1:8000"}}
PY
if ! curl -sf http://127.0.0.1:8888/api >/dev/null 2>&1; then
  ( cd "$ROOT"; exec setsid nohup "$PY" -m jupyter lab --no-browser --allow-root --ip=127.0.0.1 --port=8888 \
      --config="$ROOT/runtime/jupyter_hub_config.py" \
      --ServerApp.root_dir="$ROOT" --IdentityProvider.token='' --ServerApp.password='' ) > "$ROOT/runtime/logs/jupyter.log" 2>&1 &
  for _ in $(seq 30); do curl -sf http://127.0.0.1:8888/api >/dev/null 2>&1 && break; sleep 1; done
fi
echo "Notebooks: http://localhost:8888/lab/tree/notebooks"
