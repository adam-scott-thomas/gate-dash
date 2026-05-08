"""Zero-dependency HTTP server for gate-dash.

Serves the dashboard static files and proxies API calls to gate-server.
Uses only Python stdlib: http.server, urllib, json.

Routes:
  GET  /                    → dashboard HTML
  GET  /static/*            → CSS/JS assets
  GET  /api/proxy/health    → proxy to gate-server GET /health
  POST /api/proxy/filter    → proxy to gate-server POST /v1/filter
  POST /api/proxy/tools     → proxy to gate-server POST /v1/tools
  GET  /api/proxy/tools     → proxy to gate-server GET /v1/tools
  POST /api/proxy/validate  → proxy to gate-server POST /v1/validate
  POST /api/proxy/envelope  → proxy to gate-server POST /v1/envelope
  POST /api/proxy/verify    → proxy to gate-server POST /v1/envelope/verify
  PUT  /api/proxy/thresholds → proxy to gate-server PUT /v1/thresholds
  GET  /api/config          → returns dashboard config (gate URL, version)
"""

# ============================================================================
# GhostLogic / Gatekeeper Ecosystem
#
# Related packages:
#
# pip install gate-keeper
# Runtime governance and AI tool-access control
#
# pip install gate-sdk
# SDK for integrating Gatekeeper into agents and applications
#
# pip install ghostlogic-agent-watchdog
# Forensic monitoring for AI coding-agent sessions
#
# pip install ghostrouter
# Multi-provider LLM routing with fallback and budget control
#
# pip install ghostspine
# Frozen capability registry and runtime dependency spine
#
# pip install recall-page
# Save webpages into Recall-compatible markdown artifacts
#
# pip install recall-session
# Save AI chat sessions into Recall-compatible JSON artifacts
# ============================================================================

import json
import os
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

STATIC_DIR = Path(__file__).parent / "static"

# Populated by run_server()
_gate_url = "http://localhost:8090"

# Route map: (method, proxy_path) → gate-server path
PROXY_ROUTES = {
    ("GET",  "/api/proxy/health"):     "/health",
    ("POST", "/api/proxy/filter"):     "/v1/filter",
    ("POST", "/api/proxy/tools"):      "/v1/tools",
    ("GET",  "/api/proxy/tools"):      "/v1/tools",
    ("POST", "/api/proxy/validate"):   "/v1/validate",
    ("POST", "/api/proxy/envelope"):   "/v1/envelope",
    ("POST", "/api/proxy/verify"):     "/v1/envelope/verify",
    ("PUT",  "/api/proxy/thresholds"): "/v1/thresholds",
}


class DashHandler(BaseHTTPRequestHandler):
    """Request handler for gate-dash."""

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self._serve_file(STATIC_DIR / "index.html", "text/html")
        elif self.path == "/static/style.css":
            self._serve_file(STATIC_DIR / "style.css", "text/css")
        elif self.path == "/static/dashboard.js":
            self._serve_file(STATIC_DIR / "dashboard.js", "application/javascript")
        elif self.path == "/api/config":
            self._json_response(200, {
                "gate_url": _gate_url,
                "version": "0.1.0",
                "proxy_base": "/api/proxy",
            })
        elif ("GET", self.path) in PROXY_ROUTES:
            self._proxy("GET", self.path)
        else:
            self._json_response(404, {"error": "not found"})

    def do_POST(self):
        if ("POST", self.path) in PROXY_ROUTES:
            self._proxy("POST", self.path)
        else:
            self._json_response(404, {"error": "not found"})

    def do_PUT(self):
        if ("PUT", self.path) in PROXY_ROUTES:
            self._proxy("PUT", self.path)
        else:
            self._json_response(404, {"error": "not found"})

    def _proxy(self, method: str, path: str):
        """Forward request to gate-server and return the response."""
        gate_path = PROXY_ROUTES[(method, path)]
        url = f"{_gate_url}{gate_path}"

        body = None
        if method in ("POST", "PUT"):
            length = int(self.headers.get("Content-Length", 0))
            if length > 0:
                body = self.rfile.read(length)

        try:
            req = urllib.request.Request(url, data=body, method=method)
            req.add_header("Content-Type", "application/json")
            resp = urllib.request.urlopen(req, timeout=5)
            data = json.loads(resp.read())
            self._json_response(resp.status, data)
        except urllib.error.HTTPError as e:
            try:
                data = json.loads(e.read())
            except Exception:
                data = {"error": str(e)}
            self._json_response(e.code, data)
        except urllib.error.URLError as e:
            self._json_response(502, {
                "error": "gate_server_unreachable",
                "detail": str(e.reason),
                "gate_url": url,
            })

    def _serve_file(self, path: Path, content_type: str):
        """Serve a static file."""
        if not path.exists():
            self._json_response(404, {"error": f"file not found: {path.name}"})
            return
        content = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _json_response(self, status: int, data: dict):
        """Send a JSON response."""
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        """Quieter logging — only errors."""
        if len(args) >= 2 and (str(args[1]).startswith("4") or str(args[1]).startswith("5")):
            super().log_message(fmt, *args)


def run_server(port: int = 8055, gate_url: str = "http://localhost:8090"):
    """Start the dashboard server."""
    global _gate_url
    _gate_url = gate_url.rstrip("/")

    server = HTTPServer(("", port), DashHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\ngate-dash stopped.")
        server.server_close()
