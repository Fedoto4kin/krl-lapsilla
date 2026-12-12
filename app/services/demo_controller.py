"""Scripted attract walkthrough for the food theme trail."""

from __future__ import annotations

import random
from contextlib import contextmanager

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp

from paths import load_config

FOOD_MAP_CONFIG = "menus/food_games_map.json"
FOOD_MAP_ID = "food"
POLL_SEC = 0.4
MAP_SETTLE_SEC = 0.55
# Pause on the map so invite pulse is visible before opening a node.
MAP_NODE_OPEN_SEC = 2.2
# After scroll_to, wait so the card is on screen before tapping.
EXPLORE_SCROLL_SEC = 0.55
# Chance the robot picks a wrong answer (match / drag / assemble).
MISTAKE_CHANCE = 0.15
# Scripted drag-feed / assemble: fly the card to the target before drop.
DRAG_TO_TARGET_SEC = 0.45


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
        self._drag_pending = False
        self._exit_bound = False
        # User map progress captured before attract mode resets the trail.
        self._progress_snapshot = None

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
        self._drag_pending = False
        idle = getattr(self.app, "idle", None)
        if idle is not None:
            idle.pause()
        self._map_cfg = load_config(FOOD_MAP_CONFIG)
        badge = getattr(self.app, "demo_badge", None)
        if badge is not None:
            badge.show()
        self.bind_exit()
        self._stash_user_progress()
        self.app.reset_map_progress(FOOD_MAP_ID)
        with self._inject():
            # Carousel, not kiosk intro — need main_menu under the food map.
            enter = getattr(self.app, "enter_main_menu", None)
            if enter is not None:
                enter()
            else:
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
        self._drag_pending = False
        self._cancel()
        badge = getattr(self.app, "demo_badge", None)
        if badge is not None:
            badge.hide()
        self.unbind_exit()
        self._restore_user_progress()
        idle = getattr(self.app, "idle", None)
        if idle is not None:
            idle.resume()

    def _stash_user_progress(self):
        progress = getattr(self.app, "progress", None)
        if progress is None:
            self._progress_snapshot = None
            return
        self._progress_snapshot = progress.snapshot_map(FOOD_MAP_ID)

    def _restore_user_progress(self):
        snapshot = self._progress_snapshot
        self._progress_snapshot = None
        if snapshot is None:
            return
        progress = getattr(self.app, "progress", None)
        if progress is None:
            return
        progress.restore_map(FOOD_MAP_ID, snapshot)
        screen = None
        sm = getattr(self.app, "sm", None)
        if sm is not None and getattr(sm, "current", None) == "game_select":
            screen = sm.get_screen("game_select")
        refresh = getattr(screen, "_refresh_progress", None) if screen else None
        if refresh is not None:
            refresh()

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
            if name in ("main_menu", "intro"):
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
        elif name in ("main_menu", "intro"):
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

    def _fly_then_drop(self, card, target, on_drop):
        """Animate the card onto the target, then run accept/reject."""
        if card is None or target is None:
            return False
        self._drag_pending = True

        def arrive():
            self._drag_pending = False
            if not self.active:
                snap = getattr(card, "snap_home", None)
                if snap is not None:
                    snap()
                return
            with self._inject():
                on_drop()

        with self._inject():
            drag_toward = getattr(card, "drag_toward", None)
            if drag_toward is not None:
                drag_toward(
                    target, on_complete=arrive, duration=DRAG_TO_TARGET_SEC
                )
            else:
                arrive()
        return True

    def _step_drag(self):
        screen = self.app.sm.get_screen("drag_feed")
        if not getattr(screen, "round_running", False):
            return
        if getattr(screen, "input_locked", True) or self._drag_pending:
            return
        mapping = getattr(screen, "_mapping", None) or {}
        fed = getattr(screen, "_fed", set())
        food_cards = getattr(screen, "_food_cards", {}) or {}
        targets = getattr(screen, "_targets", None) or {}
        for animal_id, food_id in mapping.items():
            if animal_id in fed:
                continue
            target = targets.get(animal_id)
            if target is None:
                continue
            mistake = self._roll_mistake()
            if mistake:
                wrong = [
                    c
                    for fid, c in food_cards.items()
                    if fid != food_id
                    and c is not None
                    and not getattr(c, "placed", False)
                ]
                if not wrong:
                    mistake = False
                    card = food_cards.get(food_id)
                else:
                    card = random.choice(wrong)
            else:
                card = food_cards.get(food_id)
            if card is None or getattr(card, "placed", False):
                continue

            if mistake:

                def reject(c=card, scr=screen):
                    scr._reject_drop(c)

                self._fly_then_drop(card, target, reject)
            else:

                def accept(c=card, aid=animal_id, scr=screen):
                    scr._accept_drop(c, aid)

                self._fly_then_drop(card, target, accept)
            return

    def _step_assemble(self):
        screen = self.app.sm.get_screen("pair_review")
        if not getattr(screen, "round_running", False):
            return
        if getattr(screen, "input_locked", True) or self._drag_pending:
            return
        if self._press_next_if_ready(screen):
            return
        mapping = getattr(screen, "_mapping", None) or {}
        placed = getattr(screen, "_placed", set())
        pieces = getattr(screen, "_pieces", {}) or {}
        slots = getattr(screen, "_slot_by_animal", None) or {}
        for animal_id, option_id in mapping.items():
            if animal_id in placed:
                continue
            target = slots.get(animal_id)
            if target is None:
                continue
            mistake = self._roll_mistake()
            if mistake:
                wrong = [
                    c
                    for oid, c in pieces.items()
                    if oid != option_id
                    and c is not None
                    and not getattr(c, "placed", False)
                ]
                if not wrong:
                    mistake = False
                    card = pieces.get(option_id)
                else:
                    card = random.choice(wrong)
            else:
                card = pieces.get(option_id)
            if card is None or getattr(card, "placed", False):
                continue

            if mistake:

                def reject(c=card, scr=screen):
                    scr._reject_drop(c, scr._unlock)

                self._fly_then_drop(card, target, reject)
            else:

                def accept(c=card, aid=animal_id, oid=option_id, scr=screen):
                    scr._accept_assemble(aid, oid, c)

                self._fly_then_drop(card, target, accept)
            return
