"""OAuth-authenticated proxy in front of garmin_mcp (Google as IdP).

garmin_mcp itself performs no authentication on its HTTP endpoint, so it is
bound to 127.0.0.1 only (see start.sh). This proxy is the sole public-facing
process: it terminates MCP OAuth (Google as identity provider, with the DCR
interface claude.ai expects) and forwards authenticated traffic to the
backend. An allowlist restricts access to specific Google account emails --
without it, ANY Google account could authorize and reach your Garmin data.

Required environment variables (set as Fly secrets):
  GOOGLE_CLIENT_ID       - from Google Cloud Console OAuth client
  GOOGLE_CLIENT_SECRET   - from Google Cloud Console OAuth client
  ALLOWED_EMAILS         - comma-separated Google emails, e.g. "you@gmail.com"
  BASE_URL               - public URL of this app, e.g. "https://garmin-mcp.fly.dev"
"""

import os

from fastmcp.server import create_proxy
from fastmcp.server.auth.providers.google import GoogleProvider
from fastmcp.server.dependencies import get_access_token
from fastmcp.server.middleware import Middleware, MiddlewareContext

BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000/mcp")

ALLOWED_EMAILS = {
    e.strip().lower()
    for e in os.environ["ALLOWED_EMAILS"].split(",")
    if e.strip()
}


class GoogleAllowlistMiddleware(Middleware):
    """Reject any authenticated Google account not on the email allowlist."""

    async def on_request(self, context: MiddlewareContext, call_next):
        token = get_access_token()
        claims = (token.claims or {}) if token is not None else {}
        email = (claims.get("email") or "").lower()
        verified = claims.get("email_verified")
        if email not in ALLOWED_EMAILS or verified is False:
            raise PermissionError(
                f"Google account '{email or 'unknown'}' is not authorized for this server"
            )
        return await call_next(context)


auth = GoogleProvider(
    client_id=os.environ["GOOGLE_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
    base_url=os.environ["BASE_URL"],
    # "email" is required for the allowlist; default is ["openid"] only.
    required_scopes=["openid", "email"],
    # OAuth client's authorized redirect URI must be: {BASE_URL}/auth/callback
)

proxy = create_proxy(BACKEND_URL, name="Garmin Connect", auth=auth)
proxy.add_middleware(GoogleAllowlistMiddleware())

if __name__ == "__main__":
    proxy.run(
        transport="http",
        host="0.0.0.0",
        port=int(os.environ.get("PROXY_PORT", "8080")),
    )