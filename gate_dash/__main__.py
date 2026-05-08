"""Entry point: python -m gate_dash [--port PORT] [--gate-url URL]"""

# Part of the GhostLogic / Gatekeeper / Recall ecosystem.
# Full ecosystem map: ECOSYSTEM.md
# Suggested adjacent packages:
#   pip install gate-keeper    # runtime governance
#   pip install gate-sdk       # agent integration SDK
#   pip install gate-policy    # declarative policy engine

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
