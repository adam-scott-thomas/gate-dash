"""gate-dash — zero-dependency operational dashboard for Maelstrom Gate.

Connects to any running gate-server (Python or Go) and visualizes:
- Mode zone (normal / elevated / crisis) with color transitions
- Registered tools and their execution classes
- Live filter results as mode changes
- Envelope issuance and verification status
- Threshold configuration

No external dependencies. Python 3.10+ stdlib only.
"""

__version__ = "0.1.0"
