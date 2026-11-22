"""Linux touch input bootstrap — must run before Window is created.

Desktop under Cinnamon/GNOME: touch goes through X11→SDL. The DE's
multi-finger gestures then compete with in-app swipes (carousel, map
scroll) and can steal focus. Exclusive ``mtdev`` on the panel avoids that,
but needs read access to ``/dev/input/event*`` (group ``input``).

Policy:
- Always ``mouse,disable_multitouch`` (no ctrl/right-click ghost dots).
- Strip the stock ``%(name)s = probesysfs`` blanket (it also matches the
  touchpad and fails noisily without ``input``).
- If the panel node is readable, bind ``mtdev`` to the touchscreen only.
"""

from __future__ import annotations

import os
import re

from kivy.config import Config
from kivy.utils import platform

# Real panels we have seen / expect. Touchpad excluded via negative lookahead.
_TOUCHSCREEN_RE = (
    r"^(?!.*Touchpad).*(?:Touchscreen|SYNA|Goodix|GXTP738|"
    r"ILITEK|ELAN|eGalax|Atmel|Weida|Wacom)"
)


def _panel_event_readable() -> bool:
    """True when at least one non-touchpad ABS panel node is readable."""
    try:
        text = open("/proc/bus/input/devices", encoding="utf-8", errors="ignore").read()
    except OSError:
        return False
    pat = re.compile(_TOUCHSCREEN_RE, re.IGNORECASE)
    for block in text.split("\n\n"):
        name_m = re.search(r'^N: Name="([^"]+)"', block, re.M)
        handlers_m = re.search(r"^H: Handlers=.*\bevent(\d+)", block, re.M)
        if not name_m or not handlers_m:
            continue
        if not pat.search(name_m.group(1)):
            continue
        path = f"/dev/input/event{handlers_m.group(1)}"
        if os.access(path, os.R_OK):
            return True
    return False


def apply_input_config() -> None:
    Config.set("input", "mouse", "mouse,disable_multitouch")
    if platform != "linux":
        return

    for option in list(Config.options("input")):
        value = Config.get("input", option)
        if "probesysfs" in value or "mtdev" in value:
            Config.remove_option("input", option)

    if _panel_event_readable():
        # Exclusive panel path — DE gestures won't see the same contacts.
        Config.set(
            "input",
            "touchscreen",
            "probesysfs,provider=mtdev,use_regex=1,match=" + _TOUCHSCREEN_RE,
        )
        Config.set("input", "mouse", "mouse,disable_multitouch,disable_on_activity")
