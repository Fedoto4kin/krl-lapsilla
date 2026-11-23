"""Size gate: do not fire on the unset 0×0 / 1px default, then one extra frame."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from widgets.when_sized import call_when_sized, has_real_size  # noqa: E402


class _Geom:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self._handlers = {"size": [], "pos": []}

    def bind(self, **kwargs):
        for key, fn in kwargs.items():
            self._handlers[key].append(fn)

    def unbind(self, **kwargs):
        for key, fn in kwargs.items():
            self._handlers[key].remove(fn)

    def emit(self, key):
        for fn in list(self._handlers[key]):
            fn(self, None)


class WhenSizedTests(unittest.TestCase):
    def test_real_size_is_larger_than_one_pixel(self):
        self.assertFalse(has_real_size(0, 0))
        self.assertFalse(has_real_size(1, 40))
        self.assertFalse(has_real_size(40, 1))
        self.assertTrue(has_real_size(2, 2))

    def test_callback_waits_for_size_then_one_frame(self):
        widget = _Geom(0, 0)
        fired = []
        scheduled = []

        def schedule_once(fn, delay):
            scheduled.append(delay)
            scheduled.append(fn)
            return None

        with patch("widgets.when_sized.Clock.schedule_once", schedule_once):
            call_when_sized([widget], lambda: fired.append("go"))
            self.assertEqual(scheduled, [])
            widget.width = 20
            widget.height = 30
            widget.emit("size")

        self.assertEqual(widget._handlers["size"], [])
        self.assertEqual(widget._handlers["pos"], [])
        self.assertEqual(scheduled[0], 0)
        self.assertEqual(fired, [])
        scheduled[1](0)
        self.assertEqual(fired, ["go"])

    def test_already_sized_widget_still_waits_one_frame(self):
        widget = _Geom(12, 12)
        scheduled = []

        def schedule_once(fn, delay):
            scheduled.append(fn)
            return None

        with patch("widgets.when_sized.Clock.schedule_once", schedule_once):
            call_when_sized([widget], lambda: None)

        self.assertEqual(len(scheduled), 1)
        self.assertEqual(widget._handlers["size"], [])


if __name__ == "__main__":
    unittest.main()
