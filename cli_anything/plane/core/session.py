"""Session management for plane-cli.

Maintains operational state across CLI commands:
- Default workspace slug
- Cached project ID for convenience
"""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Session:
    """plane-cli session state."""

    workspace_slug: str = ""
    project_id: str = ""
    last_result: Optional[dict] = None

    def __post_init__(self):
        if not self.workspace_slug:
            self.workspace_slug = os.environ.get("PLANE_WORKSPACE_SLUG", "")

    def status(self) -> dict:
        return {
            "workspace_slug": self.workspace_slug or "(not set)",
            "project_id": self.project_id or "(not set)",
            "api_host_url": os.environ.get("PLANE_API_HOST_URL", "(not set)"),
            "api_key": _mask(os.environ.get("PLANE_API_KEY", "")),
        }


def _mask(val: str) -> str:
    if not val:
        return "(not set)"
    if len(val) <= 12:
        return "****"
    return val[:10] + "..." + val[-4:]
