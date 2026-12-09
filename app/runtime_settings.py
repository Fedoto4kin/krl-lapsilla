"""Process-wide runtime flags (env).

Until P2 `mobile.json` / `kiosk_*.json`, this is the switchboard.

Idle auto-return is a **kiosk** concern. The ordinary app build leaves it off
(`KRL_IDLE` defaults to false). Museum/kiosk: `KRL_IDLE=1`, optional seconds
via `KRL_IDLE_MENU_SEC` / `KRL_IDLE_GAME_SEC`.

Linux multi-app museum shell lives in sibling `krl-kiosk-shell` (side panel).
`KRL_KIOSK=1` turns on desktop fullscreen + hide cursor (and idle unless
`KRL_IDLE` is set explicitly).

Fullscreen default is Kivy ``auto`` → SDL ``FULLSCREEN_DESKTOP`` (same idea as
Qt ``showFullScreen()`` in voices-of-krl): covers the monitor, does not change
display mode. ``KRL_FULLSCREEN_EXCLUSIVE=1`` → true SDL exclusive (can break
multi-monitor / Cinnamon) — only for special stands.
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

# Museum shell / stand: fullscreen window + no mouse cursor.
KRL_KIOSK = env_flag("KRL_KIOSK", default=False)

# App/mobile: off. Explicit KRL_IDLE wins; else kiosk implies idle on.
_idle_raw = _env("KRL_IDLE")
if _idle_raw is None:
    KRL_IDLE = KRL_KIOSK
else:
    KRL_IDLE = env_flag("KRL_IDLE", default=False)

KRL_IDLE_MENU_SEC = env_float("KRL_IDLE_MENU_SEC", DEFAULT_IDLE_MENU_SEC)
KRL_IDLE_GAME_SEC = env_float("KRL_IDLE_GAME_SEC", DEFAULT_IDLE_GAME_SEC)

# Window chrome when launched from kiosk shell (or manual stand).
KRL_FULLSCREEN = env_flag("KRL_FULLSCREEN", default=KRL_KIOSK)
KRL_HIDE_CURSOR = env_flag("KRL_HIDE_CURSOR", default=KRL_KIOSK)
# Exclusive video-mode fullscreen (not the default; prefer desktop fullscreen).
KRL_FULLSCREEN_EXCLUSIVE = env_flag("KRL_FULLSCREEN_EXCLUSIVE", default=False)

# Always-on-top left EdgeTab of sibling krl-kiosk-shell (`side_panel.TAB_WIDTH`).
# Map hitboxes must stay clear of this strip when KRL_KIOSK=1; do not rebuild
# the shell UI here.
KIOSK_SHELL_TAB_PX = 42


def map_margin_left() -> float:
    """Left dead zone for map nodes (shell tab under KRL_KIOSK)."""
    return float(KIOSK_SHELL_TAB_PX) if KRL_KIOSK else 0.0
