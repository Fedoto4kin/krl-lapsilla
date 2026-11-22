"""Linux touch bootstrap: no blanket probesysfs; mtdev only if panel readable."""

from unittest import mock

from kivy.config import Config

from bootstrap_input import _TOUCHSCREEN_RE, apply_input_config


def test_touchscreen_regex_keeps_panel_drops_touchpad():
    import re

    pat = re.compile(_TOUCHSCREEN_RE, re.IGNORECASE)
    assert pat.match("SYNA2393:00 06CB:19AB")
    assert pat.match("Goodix Capacitive TouchScreen")
    assert not pat.match("GXTP7863:00 27C6:01E0 Touchpad")


def test_apply_without_readable_panel_strips_probesysfs():
    Config.set("input", "mouse", "mouse")
    Config.set("input", "%(name)s", "probesysfs")
    with mock.patch("bootstrap_input._panel_event_readable", return_value=False):
        apply_input_config()
    assert "disable_multitouch" in Config.get("input", "mouse")
    for option in Config.options("input"):
        value = Config.get("input", option)
        assert "probesysfs" not in value
        assert "mtdev" not in value


def test_apply_with_readable_panel_binds_mtdev():
    Config.set("input", "mouse", "mouse")
    Config.set("input", "%(name)s", "probesysfs")
    with mock.patch("bootstrap_input._panel_event_readable", return_value=True):
        apply_input_config()
    assert Config.has_option("input", "touchscreen")
    value = Config.get("input", "touchscreen")
    assert "mtdev" in value
    assert "use_regex=1" in value
    assert "disable_on_activity" in Config.get("input", "mouse")
