"""Kiosk idle: quiet time → intro screensaver and a fresh progress file.

Runs only for the kiosk build (`kiosk=True`). Web/android/desktop stay quiet.
Does not start the demo robot.
"""

from __future__ import annotations

from typing import Callable

from kivy.clock import Clock
from kivy.core.window import Window

from runtime_settings import DEFAULT_IDLE_SEC

# Already on the screensaver: no timer.
SCREENSAVER_SCREEN = "intro"

DEFAULT_TIMEOUT_SEC = DEFAULT_IDLE_SEC

ACTION_HOME = "home"


def idle_action(screen_name: str | None) -> str | None:
    """Home (screensaver) everywhere except the intro itself."""
    if not screen_name or screen_name == SCREENSAVER_SCREEN:
        return None
    return ACTION_HOME


def idle_timeout(
    screen_name: str | None,
    *,
    timeout_sec: float = DEFAULT_TIMEOUT_SEC,
) -> float | None:
    """Seconds until idle fires, or None on the screensaver."""
    if idle_action(screen_name) is None:
        return None
    return float(timeout_sec)


class IdleService:
    """Window activity → reset timer; on fire → reset progress, go_home."""

    def __init__(
        self,
        app,
        *,
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        enabled: bool = True,
        kiosk: bool = False,
        clock=None,
    ):
        self.app = app
        self.timeout_sec = float(timeout_sec)
        self.kiosk = bool(kiosk)
        # Non-kiosk builds never arm the timer, even if enabled is passed.
        self.enabled = bool(enabled) and self.kiosk
        self._clock = clock if clock is not None else Clock
        self._ev = None
        self._bound = False
        self._paused = False

    @property
    def active(self) -> bool:
        return self.enabled and not self._paused and self._bound

    def start(self):
        if not self.enabled or self._bound:
            return
        Window.bind(
            on_touch_down=self._on_activity,
            on_key_down=self._on_activity,
        )
        self._bound = True
        self.bump()

    def stop(self):
        self._cancel()
        if not self._bound:
            return
        Window.unbind(
            on_touch_down=self._on_activity,
            on_key_down=self._on_activity,
        )
        self._bound = False

    def pause(self):
        """Halt while a manually started demo runs."""
        self._paused = True
        self._cancel()

    def resume(self):
        self._paused = False
        if self._bound and self.enabled:
            self.bump()

    def bump(self, *_args):
        """Restart the timer from the current screen (user or navigation)."""
        self._cancel()
        if not self.enabled or self._paused or not self._bound:
            return
        demo = getattr(self.app, "demo", None)
        if demo is not None and getattr(demo, "active", False):
            return
        screen = self._current_screen()
        delay = idle_timeout(screen, timeout_sec=self.timeout_sec)
        if delay is None:
            return
        self._ev = self._clock.schedule_once(self._fire, delay)

    def _current_screen(self) -> str | None:
        sm = getattr(self.app, "sm", None)
        if sm is not None and getattr(sm, "current", None):
            return sm.current
        nav = getattr(self.app, "nav", None)
        if nav is not None:
            return nav.current()
        return None

    def _on_activity(self, *_args):
        self.bump()
        return False

    def _cancel(self):
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None

    def _fire(self, *_args):
        self._ev = None
        if not self.enabled or self._paused:
            return
        demo = getattr(self.app, "demo", None)
        if demo is not None and getattr(demo, "active", False):
            return
        if idle_action(self._current_screen()) is None:
            return
        reset: Callable | None = getattr(self.app, "reset_progress", None)
        if reset is not None:
            reset()
        # Kiosk go_home opens the intro screensaver. Never starts the robot.
        go_home: Callable | None = getattr(self.app, "go_home", None)
        if go_home is not None:
            go_home()
        self.bump()
