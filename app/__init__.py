"""Core application package for TechFocus BD system.

Provides compatibility re-exports for legacy imports used by tests and scripts,
for example ``from app import config`` and ``from app import ai_client``.
"""

from app.common import config
from app.integrations import ai_client

__all__ = ["config", "ai_client"]
