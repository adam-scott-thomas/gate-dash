#!/bin/bash
# gate-dash demo — start dashboard + gate-server, open browser
#
# Prerequisites:
#   - Python 3.10+
#   - gate-server running on port 8090 (or 8900 for Python version)
#
# Usage:
#   # Start gate-server first (in another terminal):
#   cd /path/to/gate-server && python -m gate_server
#   # Or for Go server:
#   cd /path/to/gate-server-go && go run ./cmd/gated
#
#   # Then start dashboard:
#   ./demo.sh
#   # Or with custom gate-server URL:
#   ./demo.sh http://localhost:8900

GATE_URL="${1:-http://localhost:8090}"
DASH_PORT=8055

echo "=== gate-dash demo ==="
echo "  Gate server: $GATE_URL"
echo "  Dashboard:   http://localhost:$DASH_PORT"
echo ""
echo "Steps:"
echo "  1. Click 'Load Demo Tools' to register 5 tools"
echo "  2. Drag the mode slider to see tools appear/disappear"
echo "  3. Enable 'Auto-poll' for live updates"
echo "  4. Try the envelope build → verify → tamper flow"
echo "  5. Override thresholds and watch the filter change"
echo "  6. Check the event log at the bottom"
echo ""

python -m gate_dash --port $DASH_PORT --gate-url "$GATE_URL"
