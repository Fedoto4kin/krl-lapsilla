"""Process-wide runtime flags (env).

Until P2 `mobile.json` / `kiosk_*.json`, this is the switchboard.

Idle auto-return is a **kiosk** concern. The ordinary app build leaves it off
(`KRL_IDLE` defaults to false). Museum/kiosk: `KRL_IDLE=1`, optional seconds
via `KRL_IDLE_MENU_SEC` / `KRL_IDLE_GAME_SEC`.
"""

from __future__ import annotations

import os


def _env(name: str) -> str | None:
    raw = os.environ.get(name)
    if raw is None:
        return None
    stripped = raw.strip()
    return stripped if stripped else None


def env_flag(name: str, default: bool) -> bool:
    raw = _env(name)
    if raw is None:
        return default
    return raw.lower() not in ("0", "false", "off", "no")


def env_float(name: str, default: float) -> float:
    raw = _env(name)
    if raw is None:
        return float(default)
    return float(raw)


# Fallback seconds when idle is enabled (kids linger on map / in games).
DEFAULT_IDLE_MENU_SEC = 120.0
DEFAULT_IDLE_GAME_SEC = 180.0

# App/mobile: off. Kiosk: export KRL_IDLE=1 (later: kiosk mode JSON).
KRL_IDLE = env_flag("KRL_IDLE", default=False)
KRL_IDLE_MENU_SEC = env_float("KRL_IDLE_MENU_SEC", DEFAULT_IDLE_MENU_SEC)
KRL_IDLE_GAME_SEC = env_float("KRL_IDLE_GAME_SEC", DEFAULT_IDLE_GAME_SEC)
