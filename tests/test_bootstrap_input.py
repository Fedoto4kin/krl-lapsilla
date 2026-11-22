"""Linux touch bootstrap: probesysfs must not grab the laptop touchpad."""

from kivy.config import Config

from bootstrap_input import _TOUCHSCREEN_RE, apply_input_config


def test_touchscreen_regex_keeps_panel_drops_touchpad():
    import re

    pat = re.compile(_TOUCHSCREEN_RE, re.IGNORECASE)
    assert pat.match("SYNA2393:00 06CB:19AB")
    assert pat.match("Goodix Capacitive TouchScreen")
    assert pat.match("GXTP738X:00 27C6:0114")
    assert not pat.match("GXTP7863:00 27C6:01E0 Touchpad")
    assert not pat.match("ELAN Touchpad")


def test_apply_input_config_sets_mouse_and_touchscreen():
    apply_input_config()
    mouse = Config.get("input", "mouse")
    assert "disable_multitouch" in mouse
    assert Config.has_option("input", "touchscreen")
    value = Config.get("input", "touchscreen")
    assert "probesysfs" in value
    assert "use_regex=1" in value
    # No blanket probesysfs template left.
    for option in Config.options("input"):
        if option == "touchscreen":
            continue
        assert "probesysfs" not in Config.get("input", option)
