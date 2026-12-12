"""Process-wide runtime flags (env).

Until P2 `mobile.json` / `kiosk_*.json`, this is the switchboard.

Idle auto-return is a **kiosk** concern. It runs only when `KRL_KIOSK=1`
(`KRL_IDLE=0` can turn it off on a stand). `KRL_IDLE=1` without the kiosk
flag does nothing: web/android/desktop never show the screensaver or clear
progress. After `KRL_IDLE_SEC` (default 15 minutes) the intro opens and map
progress is cleared. Idle does not start the demo robot.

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


# Screensaver after this much quiet time (kiosk). Not the old 2/3-minute return.
DEFAULT_IDLE_SEC = 15 * 60

# Museum shell / stand: fullscreen window + no mouse cursor.
KRL_KIOSK = env_flag("KRL_KIOSK", default=False)

# Screensaver only on the kiosk build. KRL_IDLE=0 opts a stand out.
# KRL_IDLE=1 on web/android/desktop does not turn it on.
# GameApp prefers idle_from_profile(profile.idle_default()) so KRL_BUILD wins.
_idle_raw = _env("KRL_IDLE")
if not KRL_KIOSK:
    KRL_IDLE = False
elif _idle_raw is None:
    KRL_IDLE = True
else:
    KRL_IDLE = env_flag("KRL_IDLE", default=False)


def idle_from_profile(default: bool) -> bool:
    """Env override only when the profile allows a screensaver."""
    if not default:
        return False
    if _env("KRL_IDLE") is None:
        return True
    return env_flag("KRL_IDLE", default=False)

KRL_IDLE_SEC = env_float("KRL_IDLE_SEC", DEFAULT_IDLE_SEC)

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
