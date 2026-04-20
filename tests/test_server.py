"""Tests for gate-dash server — zero dependencies, uses stdlib only."""

import json
import threading
import time
import unittest
import urllib.request
import urllib.error
from http.server import HTTPServer

import gate_dash.server as dash_server
from gate_dash.server import DashHandler, STATIC_DIR


def _start_server(port=18055):
    """Start a test server in a background thread."""
    # Ensure gate_url points to a non-existent server for 502 test
    dash_server._gate_url = "http://127.0.0.1:19999"
    server = HTTPServer(("127.0.0.1", port), DashHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.2)
    return server


def _get(path, port=18055):
    url = f"http://127.0.0.1:{port}{path}"
    try:
        resp = urllib.request.urlopen(url, timeout=3)
        return resp.status, resp.read(), resp.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def _post(path, body, port=18055, timeout=10):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        resp = urllib.request.urlopen(req, timeout=timeout)
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


class TestDashServer(unittest.TestCase):
    """Test the dashboard HTTP server (no gate-server needed)."""

    @classmethod
    def setUpClass(cls):
        cls.server = _start_server()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_index_serves_html(self):
        status, body, headers = _get("/")
        self.assertEqual(status, 200)
        self.assertIn(b"gate-dash", body)
        self.assertIn("text/html", headers.get("Content-Type", ""))

    def test_css_serves(self):
        status, body, headers = _get("/static/style.css")
        self.assertEqual(status, 200)
        self.assertIn(b"--bg:", body)
        self.assertIn("text/css", headers.get("Content-Type", ""))

    def test_js_serves(self):
        status, body, headers = _get("/static/dashboard.js")
        self.assertEqual(status, 200)
        self.assertIn(b"filterTools", body)
        self.assertIn("javascript", headers.get("Content-Type", ""))

    def test_config_endpoint(self):
        status, body, _ = _get("/api/config")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["version"], "0.1.0")
        self.assertIn("gate_url", data)

    def test_404_unknown_path(self):
        status, body, _ = _get("/nonexistent")
        self.assertEqual(status, 404)

    def test_proxy_without_gate_returns_502(self):
        """Proxy calls fail gracefully when gate-server isn't running."""
        status, data = _post("/api/proxy/filter", {"mode": 0.5})
        self.assertEqual(status, 502)
        self.assertEqual(data["error"], "gate_server_unreachable")


if __name__ == "__main__":
    unittest.main()
