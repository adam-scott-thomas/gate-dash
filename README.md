# gate-dash

[![status](https://img.shields.io/badge/status-v0.1.0-blue)]()
[![tests](https://img.shields.io/badge/tests-19_passing-brightgreen)]()
[![license](https://img.shields.io/badge/license-Apache_2.0-green)]()

> Zero-dependency operational dashboard for Maelstrom Gate.

Single-process HTTP proxy + static UI. Python 3.10 stdlib only — `http.server`,
`urllib`, and bundled HTML/CSS/JS. Useful on air-gapped boxes, ops laptops, and
anywhere `pip install starlette` is not happening.

## Install

```bash
pip install gate-dash  # once published
# or from source:
pip install -e .
```

## Run

```bash
gate-dash --gate-url http://localhost:8090
# or: python -m gate_dash --port 8055 --gate-url http://localhost:8090
# then: open http://localhost:8055
```

## What it shows

- Mode zone (normal / elevated / crisis) with live color transitions
- Registered tools and their execution classes
- Live filter result as mode moves
- Envelope issuance + verification status
- Configured thresholds

All data pulled from any running `gate-server` (Python or Go) — gate-dash is a
pure viewer, it stores nothing.

## Why "dash" and "dashboard"

`gate-dash` is the stdlib-only ops viewer. `gate-dashboard` is the full FastAPI
web app with auth, policy views, and persisted state. Pick one.

## Tests

```bash
pip install -e .[test]
pytest tests/
```

19 tests covering the HTTP proxy, demo flow, and rendering against a mock gate
server.

## How it fits

Layer 3 (observability) in [Maelstrom Gate](https://github.com/adam-scott-thomas/maelstrom-gate).
Pairs with `gate-server` or `gate-server-go`.

## License

Apache-2.0.
