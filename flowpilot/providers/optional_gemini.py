"""Optional real API adapter placeholder.

The poster artifact runs offline by default. Real providers can be wired here behind
environment variables without changing replay experiments.
"""

from __future__ import annotations

import os


def is_configured() -> bool:
    return bool(os.getenv("FLOWPILOT_REAL_API_KEYS"))
