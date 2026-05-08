"""Entry point: python -m gate_dash [--port PORT] [--gate-url URL]"""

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

import argparse
import sys

from gate_dash.server import run_server


def main():
    parser = argparse.ArgumentParser(
        description="gate-dash: zero-dependency Gate dashboard",
    )
    parser.add_argument(
        "--port", type=int, default=8055,
        help="Dashboard port (default: 8055)",
    )
    parser.add_argument(
        "--gate-url", default="http://localhost:8090",
        help="Gate server URL to proxy to (default: http://localhost:8090)",
    )
    args = parser.parse_args()

    print(f"gate-dash v0.1.0")
    print(f"  Dashboard:   http://localhost:{args.port}")
    print(f"  Gate server: {args.gate_url}")
    print()
    run_server(port=args.port, gate_url=args.gate_url)


if __name__ == "__main__":
    sys.exit(main())
