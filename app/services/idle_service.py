"""Idle auto-return: map/stub → home; game → map (ТЗ / BACKLOG 0.8).

Enable and tune via `runtime_settings` / env (`KRL_IDLE`, `KRL_IDLE_*_SEC`).
App/mobile leaves idle off; kiosk turns it on.
"""

from __future__ import annotations

from typing import Callable

from kivy.clock import Clock
from kivy.core.window import Window

from runtime_settings import (
    DEFAULT_IDLE_GAME_SEC,
    DEFAULT_IDLE_MENU_SEC,
)

HOME_SCREEN = "main_menu"
GAME_SCREENS = frozenset(
    {"match_game", "explore", "drag_feed", "pair_review"}
)

DEFAULT_MENU_IDLE_SEC = DEFAULT_IDLE_MENU_SEC
DEFAULT_GAME_IDLE_SEC = DEFAULT_IDLE_GAME_SEC

ACTION_HOME = "home"
ACTION_BACK = "back"


def idle_action(screen_name: str | None) -> str | None:
    """What idle should do on this screen: home / back / nothing."""
    if not screen_name or screen_name == HOME_SCREEN:
        return None
    if screen_name in GAME_SCREENS:
        return ACTION_BACK
    return ACTION_HOME


def idle_timeout(
    screen_name: str | None,
    *,
    menu_sec: float = DEFAULT_MENU_IDLE_SEC,
    game_sec: float = DEFAULT_GAME_IDLE_SEC,
) -> float | None:
    """Seconds until idle fires, or None if no timer on this screen."""
    action = idle_action(screen_name)
    if action is None:
        return None
    if action == ACTION_BACK:
        return float(game_sec)
    return float(menu_sec)


class IdleService:
    """Window activity → reset timer; on fire → go_home / go_back."""

    def __init__(
        self,
        app,
        *,
        menu_sec: float = DEFAULT_MENU_IDLE_SEC,
        game_sec: float = DEFAULT_GAME_IDLE_SEC,
        enabled: bool = True,
        clock=None,
    ):
        self.app = app
        self.menu_sec = float(menu_sec)
        self.game_sec = float(game_sec)
        self.enabled = bool(enabled)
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
        """Halt while demo / attract runs."""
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
        delay = idle_timeout(
            screen, menu_sec=self.menu_sec, game_sec=self.game_sec
        )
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
        action = idle_action(self._current_screen())
        if action == ACTION_HOME:
            go: Callable | None = getattr(self.app, "go_home", None)
            if go:
                go()
        elif action == ACTION_BACK:
            go_back: Callable | None = getattr(self.app, "go_back", None)
            if go_back:
                go_back()
        # Navigation hooks also bump; call again in case they do not.
        self.bump()
