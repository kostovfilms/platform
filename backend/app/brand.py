"""Central brand configuration.

Nothing in the codebase hard-codes a product name, domain, sender address or
bundle id. They all come from ``brand/brand.json`` at the repository root (or
the file named by ``BRAND_CONFIG``), and any value can be overridden per
environment with a ``BRAND_*`` variable: the JSON path ``urls.site`` maps to
``BRAND_URLS_SITE``, ``app.iosBundleId`` to ``BRAND_APP_IOS_BUNDLE_ID``.

The web clients (``brand/vite-plugin.ts``) and the mobile app
(``scripts/brand_sync.py``) read the same file with the same override rule.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "brand" / "brand.json"


def env_key(path: tuple[str, ...]) -> str:
    parts = [re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", part).upper() for part in path]
    return "BRAND_" + "_".join(parts)


def _apply_env(node: Any, path: tuple[str, ...]) -> Any:
    if isinstance(node, dict):
        return {key: _apply_env(value, path + (key,)) for key, value in node.items()}
    # An empty variable means "not set": it must not blank out the default.
    return os.environ.get(env_key(path)) or node


@lru_cache(maxsize=1)
def brand() -> dict[str, Any]:
    path = Path(os.environ.get("BRAND_CONFIG") or DEFAULT_PATH)
    return _apply_env(json.loads(path.read_text(encoding="utf-8")), ())


def name() -> str:
    return brand()["name"]


def slug() -> str:
    return brand()["slug"]


def url(which: str) -> str:
    """Public base URL of ``site`` / ``h5`` / ``admin`` / ``api``, no trailing slash."""
    return str(brand()["urls"][which]).rstrip("/")


def user_agent(component: str) -> str:
    return f"{slug()}-{component}"
