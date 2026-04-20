# gate-dash Integration

## Architecture

```
Browser  →  gate-dash (stdlib server, :8055)  →  gate-server (:8090 or :8900)
                 ↓                                      ↓
           static HTML/CSS/JS                    gate-core (in-process)
           event log (client-side)               tool filtering
           mode history (client-side)            envelope signing
```

gate-dash is a **pure proxy dashboard**. It serves static files and forwards
API calls to gate-server. No gate-core dependency — all Gate logic runs on
the server side.

## Connections

### gate-server (Layer 1) — required

gate-dash proxies all 8 endpoints:

| Dashboard Action | Proxy Path | Gate Server Path |
|-----------------|------------|------------------|
| Health check | GET /api/proxy/health | GET /health |
| Register tools | POST /api/proxy/tools | POST /v1/tools |
| List tools | GET /api/proxy/tools | GET /v1/tools |
| Filter by mode | POST /api/proxy/filter | POST /v1/filter |
| Validate proposal | POST /api/proxy/validate | POST /v1/validate |
| Build envelope | POST /api/proxy/envelope | POST /v1/envelope |
| Verify envelope | POST /api/proxy/verify | POST /v1/envelope/verify |
| Set thresholds | PUT /api/proxy/thresholds | PUT /v1/thresholds |

Works with both servers:
- gate-server (Python/FastAPI, port 8900): `python -m gate_dash --gate-url http://localhost:8900`
- gate-server-go (Go, port 8090): `python -m gate_dash --gate-url http://localhost:8090`

### gate-policy (Layer 2) — future

If gate-policy exposes threshold override recommendations via gate-server,
the dashboard's threshold panel automatically picks them up. No direct
gate-policy dependency needed.

### gate-ctf (Layer 3) — future

The dashboard could serve as the CTF's operator view — showing the attacker's
mode signal, which tools they see, and which envelopes were issued. Embed via
iframe or run alongside the CTF server.

### gate-compliance (Layer 2) — future

The event log and mode history data could feed into gate-compliance's audit
trail. An Improver could add an export button that dumps the event log as
JSON for compliance ingestion.

## Differentiation vs gate-dashboard (Creator 4)

| Dimension | gate-dashboard | gate-dash |
|-----------|---------------|-----------|
| Dependencies | FastAPI, Uvicorn, httpx, Jinja2, maelstrom-gate, gate-policy | None (stdlib) |
| Architecture | Monolith (gate-core in-process) | Proxy (delegates to gate-server) |
| Frontend | Jinja2 server-rendered | Vanilla JS SPA |
| Install | pip install + dependencies | Just run |
| Gate coupling | Tight (imports maelstrom_gate) | Loose (HTTP only) |
| Offline demo | Yes (simulates locally) | No (needs gate-server) |
| Real-time | Not yet | Auto-poll with sparkline |

**gate-dash trades offline capability for zero coupling.** It works with ANY
gate-server implementation without importing Gate code. This makes it the
natural choice for monitoring a production deployment.
