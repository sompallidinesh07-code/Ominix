"""Compatibility path for the sign-in gate.

The real implementation lives in ``auth/auth.py``. This module stays so older
imports keep working, but there is now one dialog rather than two copies that
drifted apart: the copy here was missing the CONFIGURATION_NOT_FOUND message
and had no way past the wall when Firebase was unconfigured.
"""

from auth import show_login_gate

__all__ = ["show_login_gate"]
