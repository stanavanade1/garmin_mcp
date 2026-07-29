# Two processes, one machine:
#   garmin-mcp  (backend, 127.0.0.1:8000, no auth -- never exposed)
#   proxy.py    (public, 0.0.0.0:8080, GitHub OAuth via FastMCP OAuthProxy)
FROM python:3.12-slim

WORKDIR /app

# uv for fast installs; git needed for the git+https install of garmin_mcp
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_SYSTEM_PYTHON=1

# Pin garmin_mcp to a commit once you're happy with a version, e.g.
# git+https://github.com/stanavanade1/garmin_mcp@<commit-sha>
RUN uv pip install \
    "git+https://github.com/stanavanade1/garmin_mcp" \
    "fastmcp>=3.4,<4"

COPY proxy.py start.sh ./
RUN chmod +x /app/start.sh \
    && mkdir -p /root/.garminconnect \
    && chmod 700 /root/.garminconnect

# Garmin OAuth tokens live on the Fly volume mounted at /root/.garminconnect
EXPOSE 8080

CMD ["/app/start.sh"]
