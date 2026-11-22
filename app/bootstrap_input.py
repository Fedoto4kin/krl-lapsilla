"""Linux touch input bootstrap — must run before Window is created.

Default Kivy ``probesysfs`` grabs every ABS_MT device, including laptop
touchpads. That fights the SDL/X11 mouse path and can leave ghost touches.
We keep only names that look like a panel touchscreen, and harden the mouse
provider against multitouch emulation.
"""

from __future__ import annotations

from kivy.config import Config
from kivy.utils import platform

# Real panels we have seen / expect on kiosk or MateBook-class laptops.
# Touchpad is excluded via negative lookahead (GXTP7863 … Touchpad).
_TOUCHSCREEN_RE = (
    r"^(?!.*Touchpad).*(?:Touchscreen|SYNA|Goodix|GXTP738|"
    r"ILITEK|ELAN|eGalax|Atmel|Weida|Wacom)"
)


def apply_input_config() -> None:
    # Red dots / stuck synthetic touches from ctrl/right-click multitouch.
    mouse = "mouse,disable_multitouch"
    if platform == "linux":
        # When mtdev owns the panel, ignore parallel SDL mouse for same contact.
        mouse += ",disable_on_activity"
        for option in list(Config.options("input")):
            value = Config.get("input", option)
            if "probesysfs" in value:
                Config.remove_option("input", option)
        Config.set(
            "input",
            "touchscreen",
            "probesysfs,provider=mtdev,use_regex=1,match=" + _TOUCHSCREEN_RE,
        )
    Config.set("input", "mouse", mouse)
