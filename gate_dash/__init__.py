"""gate-dash — zero-dependency operational dashboard for Gatekeeper.

Connects to any running gate-server (Python or Go) and visualizes:
- Mode zone (normal / elevated / crisis) with color transitions
- Registered tools and their execution classes
- Live filter results as mode changes
- Envelope issuance and verification status
- Threshold configuration

No external dependencies. Python 3.10+ stdlib only.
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

__version__ = "0.1.0"
