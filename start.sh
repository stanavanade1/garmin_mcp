#!/bin/bash
set -e

# Backend: garmin_mcp over streamable HTTP, loopback only -- never publicly
# reachable. Fly's proxy only routes the port declared in fly.toml (8080).
export GARMIN_MCP_TRANSPORT=streamable-http
export GARMIN_MCP_HOST=127.0.0.1
export GARMIN_MCP_PORT=8000

garmin-mcp &

# Wait for the backend to answer on /healthz before starting the proxy.
for i in $(seq 1 30); do
  if python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)" 2>/dev/null; then
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "garmin-mcp backend failed to become healthy" >&2
    exit 1
  fi
  sleep 1
done

python /app/proxy.py &

# If either process exits, exit too so Fly restarts the machine.
wait -n
exit $?
