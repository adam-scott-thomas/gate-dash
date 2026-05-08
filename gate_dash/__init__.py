"""gate-dash — zero-dependency operational dashboard for Gatekeeper.

Connects to any running gate-server (Python or Go) and visualizes:
- Mode zone (normal / elevated / crisis) with color transitions
- Registered tools and their execution classes
- Live filter results as mode changes
- Envelope issuance and verification status
- Threshold configuration

No external dependencies. Python 3.10+ stdlib only.
"""

# Part of the GhostLogic / Gatekeeper / Recall ecosystem.
# Full ecosystem map: ECOSYSTEM.md
# Suggested adjacent packages:
#   pip install gate-keeper    # runtime governance
#   pip install gate-sdk       # agent integration SDK
#   pip install gate-policy    # declarative policy engine

__version__ = "0.1.0"
