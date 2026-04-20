"""Full demo flow test for gate-dash.

Tests the dashboard server's proxy behavior by spinning up a mock
gate-server alongside the dashboard. Exercises the complete lifecycle:
register → filter → validate → envelope → verify → tamper → thresholds.

Zero external dependencies — uses stdlib http.server for the mock.
"""

import json
import threading
import time
import unittest
import urllib.request
import urllib.error
from http.server import HTTPServer, BaseHTTPRequestHandler

import gate_dash.server as dash_server

# --- Mock gate-server ---

# In-memory state for the mock
_mock_tools = []
_mock_thresholds = {"external_action": 0.65, "state_mutation": 0.65, "high_impact": 0.35}


class MockGateHandler(BaseHTTPRequestHandler):
    """Minimal gate-server mock implementing the endpoints gate-dash proxies."""

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status": "ok"})
        elif self.path == "/v1/tools":
            self._json(200, {"tools": _mock_tools})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        body = self._read_body()

        if self.path == "/v1/tools":
            tools = body.get("tools", [])
            if not tools:
                self._json(400, {"error": "no tools"})
                return
            _mock_tools.extend(tools)
            self._json(200, {"registered": len(tools)})

        elif self.path == "/v1/filter":
            mode = body.get("mode", 0.0)
            zone = "normal" if mode <= 0.35 else "elevated" if mode <= 0.65 else "crisis"
            visible, suppressed = [], []
            for t in _mock_tools:
                cls = t.get("execution_class", "read_only")
                th = _mock_thresholds.get(cls)
                if th is not None and mode > th:
                    suppressed.append(t)
                else:
                    visible.append(t)
            self._json(200, {
                "visible": visible, "suppressed": suppressed,
                "mode": mode, "mode_zone": zone,
            })

        elif self.path == "/v1/validate":
            name = body.get("tool_name", "")
            mode = body.get("mode", 0.0)
            tool = next((t for t in _mock_tools if t["name"] == name), None)
            if not tool:
                self._json(404, {"error": "tool_not_found"})
                return
            cls = tool.get("execution_class", "read_only")
            th = _mock_thresholds.get(cls)
            if th is not None and mode > th:
                self._json(403, {"reason": "execution_class_suppressed"})
            else:
                self._json(200, {"accepted": True})

        elif self.path == "/v1/envelope":
            mode = body.get("mode", 0.0)
            zone = "normal" if mode <= 0.35 else "elevated" if mode <= 0.65 else "crisis"
            exec_mode = {"normal": "standard", "elevated": "cautious", "crisis": "minimal"}[zone]
            max_calls = {"normal": 20, "elevated": 10, "crisis": 5}[zone]
            self._json(200, {
                "tool_name": body.get("tool_name"),
                "context_id": body.get("context_id"),
                "mode": mode,
                "execution_mode": exec_mode,
                "max_tool_calls": max_calls,
                "signature": "mock-sig-abc123",
            })

        elif self.path == "/v1/envelope/verify":
            env = body.get("envelope", {})
            valid = env.get("signature") == "mock-sig-abc123" and env.get("max_tool_calls") != 9999
            self._json(200, {"valid": valid, "reason": "" if valid else "tampered"})

        else:
            self._json(404, {"error": "not found"})

    def do_PUT(self):
        body = self._read_body()
        if self.path == "/v1/thresholds":
            _mock_thresholds.update(body)
            self._json(200, {"updated": True, "thresholds": _mock_thresholds})
        else:
            self._json(404, {"error": "not found"})

    def _read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length > 0:
            return json.loads(self.rfile.read(length))
        return {}

    def _json(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # quiet


# --- Helpers ---

MOCK_PORT = 18091
DASH_PORT = 18056


def _req(method, path, body=None):
    url = f"http://127.0.0.1:{DASH_PORT}{path}"
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    try:
        resp = urllib.request.urlopen(req, timeout=10)
        return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


class TestDemoFlow(unittest.TestCase):
    """End-to-end: mock gate-server ↔ gate-dash proxy ↔ test client."""

    @classmethod
    def setUpClass(cls):
        # Reset mock state
        _mock_tools.clear()
        _mock_thresholds.update({"external_action": 0.65, "state_mutation": 0.65, "high_impact": 0.35})

        # Start mock gate-server
        cls.mock = HTTPServer(("127.0.0.1", MOCK_PORT), MockGateHandler)
        threading.Thread(target=cls.mock.serve_forever, daemon=True).start()

        # Point gate-dash at the mock
        dash_server._gate_url = f"http://127.0.0.1:{MOCK_PORT}"
        cls.dash = HTTPServer(("127.0.0.1", DASH_PORT), dash_server.DashHandler)
        threading.Thread(target=cls.dash.serve_forever, daemon=True).start()
        time.sleep(0.3)

    @classmethod
    def tearDownClass(cls):
        cls.dash.shutdown()
        cls.mock.shutdown()

    def test_01_health(self):
        status, data = _req("GET", "/api/proxy/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_02_register_tools(self):
        status, data = _req("POST", "/api/proxy/tools", {"tools": [
            {"name": "read_file", "execution_class": "read_only"},
            {"name": "analyze", "execution_class": "advisory"},
            {"name": "send_email", "execution_class": "external_action"},
            {"name": "write_db", "execution_class": "state_mutation"},
            {"name": "deploy", "execution_class": "high_impact"},
        ]})
        self.assertEqual(status, 200)
        self.assertEqual(data["registered"], 5)

    def test_03_filter_normal(self):
        status, data = _req("POST", "/api/proxy/filter", {"mode": 0.1})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["visible"]), 5)
        self.assertEqual(data["mode_zone"], "normal")

    def test_04_filter_elevated(self):
        status, data = _req("POST", "/api/proxy/filter", {"mode": 0.5})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["visible"]), 4)
        self.assertEqual(len(data["suppressed"]), 1)
        self.assertEqual(data["suppressed"][0]["name"], "deploy")

    def test_05_filter_crisis(self):
        status, data = _req("POST", "/api/proxy/filter", {"mode": 0.9})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["visible"]), 2)
        self.assertEqual(len(data["suppressed"]), 3)

    def test_06_validate_allowed(self):
        status, data = _req("POST", "/api/proxy/validate", {
            "tool_name": "read_file", "mode": 0.9,
        })
        self.assertEqual(status, 200)

    def test_07_validate_denied(self):
        status, data = _req("POST", "/api/proxy/validate", {
            "tool_name": "deploy", "mode": 0.5,
        })
        self.assertEqual(status, 403)
        self.assertEqual(data["reason"], "execution_class_suppressed")

    def test_08_validate_not_found(self):
        status, data = _req("POST", "/api/proxy/validate", {
            "tool_name": "nonexistent", "mode": 0.1,
        })
        self.assertEqual(status, 404)

    def test_09_envelope_build(self):
        status, data = _req("POST", "/api/proxy/envelope", {
            "tool_name": "read_file", "context_id": "demo", "mode": 0.5,
        })
        self.assertEqual(status, 200)
        self.assertEqual(data["execution_mode"], "cautious")
        self.assertEqual(data["max_tool_calls"], 10)

    def test_10_envelope_verify(self):
        _, env = _req("POST", "/api/proxy/envelope", {
            "tool_name": "read_file", "context_id": "demo", "mode": 0.1,
        })
        status, data = _req("POST", "/api/proxy/verify", {"envelope": env})
        self.assertEqual(status, 200)
        self.assertTrue(data["valid"])

    def test_11_envelope_tamper(self):
        _, env = _req("POST", "/api/proxy/envelope", {
            "tool_name": "read_file", "context_id": "demo", "mode": 0.1,
        })
        env["max_tool_calls"] = 9999
        status, data = _req("POST", "/api/proxy/verify", {"envelope": env})
        self.assertEqual(status, 200)
        self.assertFalse(data["valid"])

    def test_12_threshold_override(self):
        status, data = _req("PUT", "/api/proxy/thresholds", {"high_impact": 0.20})
        self.assertEqual(status, 200)

        # deploy now suppressed even at 0.25
        status, data = _req("POST", "/api/proxy/filter", {"mode": 0.25})
        suppressed_names = [t["name"] for t in data.get("suppressed", [])]
        self.assertIn("deploy", suppressed_names)

    def test_13_dashboard_html(self):
        """Dashboard still serves after all the proxy calls."""
        url = f"http://127.0.0.1:{DASH_PORT}/"
        resp = urllib.request.urlopen(url, timeout=3)
        self.assertEqual(resp.status, 200)
        self.assertIn(b"gate-dash", resp.read())


if __name__ == "__main__":
    unittest.main()
