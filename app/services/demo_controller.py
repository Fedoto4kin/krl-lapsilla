"""Scripted attract walkthrough for the food theme trail."""

from __future__ import annotations

import random
from contextlib import contextmanager

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp

from paths import load_config

FOOD_MAP_CONFIG = "menus/food_games_map.json"
POLL_SEC = 0.4
MAP_SETTLE_SEC = 0.55
# Pause on the map so invite pulse is visible before opening a node.
MAP_NODE_OPEN_SEC = 2.2
# After scroll_to, wait so the card is on screen before tapping.
EXPLORE_SCROLL_SEC = 0.55
# Chance the robot picks a wrong answer (match / drag / assemble).
MISTAKE_CHANCE = 0.15


class DemoController:
    """Drive explore → match → reverse → drag → finish on the food map."""

    def __init__(self, app):
        self.app = app
        self.active = False
        self._injecting = False
        self._ev = None
        self._open_ev = None
        self._explore_tap_ev = None
        self._map_cfg = None
        self._opening_node = False
        self._going_home = False
        self._explore_pending = False
        self._exit_bound = False

    @property
    def injecting(self) -> bool:
        return self._injecting

    @contextmanager
    def _inject(self):
        self._injecting = True
        try:
            yield
        finally:
            self._injecting = False

    def start(self):
        if self.active:
            return
        self.active = True
        self._opening_node = False
        self._going_home = False
        self._explore_pending = False
        self._map_cfg = load_config(FOOD_MAP_CONFIG)
        badge = getattr(self.app, "demo_badge", None)
        if badge is not None:
            badge.show()
        self.bind_exit()
        self.app.reset_map_progress("food")
        with self._inject():
            self.app.go_home()
        self._open_food_map()
        self._schedule(self._tick, MAP_SETTLE_SEC)

    def stop(self):
        if not self.active:
            return
        self.active = False
        self._opening_node = False
        self._going_home = False
        self._explore_pending = False
        self._cancel()
        badge = getattr(self.app, "demo_badge", None)
        if badge is not None:
            badge.hide()
        self.unbind_exit()

    def bind_exit(self):
        """Any real touch or key leaves attract mode. Injected events do not."""
        if self._exit_bound:
            return
        Window.bind(
            on_touch_down=self._on_user_touch,
            on_key_down=self._on_user_key,
        )
        self._exit_bound = True

    def unbind_exit(self):
        if not self._exit_bound:
            return
        Window.unbind(
            on_touch_down=self._on_user_touch,
            on_key_down=self._on_user_key,
        )
        self._exit_bound = False

    def _on_user_touch(self, _window, _touch):
        if self.active and not self.injecting:
            self.stop()
        return False

    def _on_user_key(self, _window, _key, *_args):
        if self.active and not self.injecting:
            self.stop()
        return False

    def _cancel(self):
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None
        if self._open_ev is not None:
            self._open_ev.cancel()
            self._open_ev = None
        if self._explore_tap_ev is not None:
            self._explore_tap_ev.cancel()
            self._explore_tap_ev = None

    def _schedule(self, callback, delay):
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None
        if not self.active:
            return
        self._ev = Clock.schedule_once(lambda *_: callback(), delay)

    def _open_food_map(self):
        with self._inject():
            screen = self.app.sm.get_screen("game_select")
            screen.start_with_config(FOOD_MAP_CONFIG)
            if self.app.sm.current != "game_select":
                self.app.go_to("game_select")

    def _tick(self):
        if not self.active:
            return
        name = self.app.sm.current
        if self._going_home:
            if name == "main_menu":
                self.stop()
                return
            with self._inject():
                self.app.go_home()
            self._schedule(self._tick, POLL_SEC)
            return

        if name == "game_select":
            self._step_map()
        elif name == "explore":
            self._step_explore()
        elif name == "match_game":
            self._step_match()
        elif name == "drag_feed":
            self._step_drag()
        elif name == "pair_review":
            self._step_assemble()
        elif name == "main_menu":
            self.stop()
            return
        self._schedule(self._tick, POLL_SEC)

    def _step_map(self):
        if self._opening_node:
            return
        screen = self.app.sm.get_screen("game_select")
        cfg = screen.menu_config or self._map_cfg
        if not cfg:
            return
        buttons = cfg.get("buttons") or []
        invite_id = screen._invite_node_id(buttons)
        if invite_id is None:
            self._going_home = True
            with self._inject():
                self.app.go_home()
            return
        btn = next((b for b in buttons if b.get("id") == invite_id), None)
        if btn is None:
            self._going_home = True
            return
        self._opening_node = True

        # Bring the invite node into view (lower trail nodes sit below the fold).
        node = (getattr(screen, "_nodes_by_id", None) or {}).get(invite_id)
        scroll = getattr(screen, "_scroll", None)
        if scroll is not None and node is not None and node.parent is not None:
            with self._inject():
                scroll.scroll_to(node, padding=dp(48), animate=True)

        def open_node(*_):
            self._open_ev = None
            if not self.active:
                self._opening_node = False
                return
            with self._inject():
                screen._handle_action(btn)
            self._opening_node = False

        if self._open_ev is not None:
            self._open_ev.cancel()
        self._open_ev = Clock.schedule_once(open_node, MAP_NODE_OPEN_SEC)

    def _press_next_if_ready(self, screen) -> bool:
        next_btn = getattr(screen, "_next_btn", None)
        if next_btn is None or next_btn.disabled or next_btn.opacity < 0.5:
            return False
        callback = getattr(next_btn, "_callback", None)
        if callback is None:
            return False
        with self._inject():
            callback()
        return True

    @staticmethod
    def _roll_mistake() -> bool:
        return random.random() < MISTAKE_CHANCE

    def _step_explore(self):
        screen = self.app.sm.get_screen("explore")
        if self._press_next_if_ready(screen):
            return
        if getattr(screen, "_busy", False) or self._explore_pending:
            return
        for card in getattr(screen, "cards", []) or []:
            if getattr(card, "locked", False):
                continue
            meta = getattr(card, "meta", None) or {}
            if not meta.get("counts_for_progress", True):
                continue
            if id(card) in screen.flipped_cards:
                continue
            scroll = getattr(screen, "_scroll", None)
            if scroll is not None and card.parent is not None:
                with self._inject():
                    scroll.scroll_to(card, padding=dp(48), animate=True)
            self._explore_pending = True

            def tap(_dt, c=card, scr=screen):
                self._explore_tap_ev = None
                self._explore_pending = False
                if not self.active or getattr(scr, "_busy", False):
                    return
                if id(c) in scr.flipped_cards:
                    return
                with self._inject():
                    scr._on_card_tap(c)

            self._explore_tap_ev = Clock.schedule_once(tap, EXPLORE_SCROLL_SEC)
            return

    def _step_match(self):
        screen = self.app.sm.get_screen("match_game")
        if not getattr(screen, "round_running", False):
            return
        if getattr(screen, "input_locked", True):
            return
        correct = getattr(screen, "correct_option", None)
        if not correct:
            return
        choice = correct
        buttons = getattr(screen, "buttons", None) or {}
        wrong = [key for key in buttons if key != correct]
        if self._roll_mistake() and wrong:
            choice = random.choice(wrong)
        with self._inject():
            screen.check_answer(choice)

    def _step_drag(self):
        screen = self.app.sm.get_screen("drag_feed")
        if not getattr(screen, "round_running", False):
            return
        if getattr(screen, "input_locked", True):
            return
        mapping = getattr(screen, "_mapping", None) or {}
        fed = getattr(screen, "_fed", set())
        food_cards = getattr(screen, "_food_cards", {}) or {}
        for animal_id, food_id in mapping.items():
            if animal_id in fed:
                continue
            card = food_cards.get(food_id)
            if card is None or getattr(card, "placed", False):
                continue
            with self._inject():
                if self._roll_mistake():
                    screen._reject_drop(card)
                else:
                    screen._accept_drop(card, animal_id)
            return

    def _step_assemble(self):
        screen = self.app.sm.get_screen("pair_review")
        if not getattr(screen, "round_running", False):
            return
        if getattr(screen, "input_locked", True):
            return
        if self._press_next_if_ready(screen):
            return
        mapping = getattr(screen, "_mapping", None) or {}
        placed = getattr(screen, "_placed", set())
        pieces = getattr(screen, "_pieces", {}) or {}
        for animal_id, option_id in mapping.items():
            if animal_id in placed:
                continue
            card = pieces.get(option_id)
            if card is None or getattr(card, "placed", False):
                continue
            with self._inject():
                if self._roll_mistake():
                    screen._reject_drop(card, screen._unlock)
                else:
                    screen._accept_assemble(animal_id, option_id, card)
            return
