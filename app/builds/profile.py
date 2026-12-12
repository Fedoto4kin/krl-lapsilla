"""Product rules per build. Screens ask the profile; they do not compare env flags.

Window chrome (fullscreen, cursor, shell margin) stays in ``runtime_settings``.
A new kiosk-vs-app difference is a method here, not another ``KRL_*`` flag.
"""

from __future__ import annotations

import os
from typing import Protocol

CTA_KIOSK = "Коснитесь экрана"
CTA_WEB = "Нажмите, чтобы начать"
CTA_ANDROID = "Коснитесь, чтобы начать"


class BuildProfile(Protocol):
    id: str

    def map_unlock_free(self) -> bool:
        """True: any catalog node. False: sequential trail."""

    def focus_invite_after_complete(self) -> bool:
        """After Next from a finished node, center the map on the next invite."""

    def demo_enabled(self) -> bool:
        """Scripted robot attract."""

    def intro_attributions(self) -> bool:
        """Footer with credits, QR, and age badge on the welcome screen."""

    def intro_cta(self) -> str:
        """Invitation under the pulse dot."""

    def home_screen(self) -> str:
        """``go_home`` / idle target. Cold start is always intro."""

    def idle_default(self) -> bool:
        """Screensaver allowed unless ``KRL_IDLE`` opts a stand out."""

    def theme_gates(self) -> bool:
        """Finished theme: carousel check and a pulsing Back on its map.

        Each theme keeps its own trail; the first game is always available.
        """


class AppProfile:
    """Web and the shared game-build defaults. Android overrides the CTA."""

    id = "web"

    def map_unlock_free(self) -> bool:
        return False

    def focus_invite_after_complete(self) -> bool:
        return True

    def demo_enabled(self) -> bool:
        return False

    def intro_attributions(self) -> bool:
        return False

    def intro_cta(self) -> str:
        return CTA_WEB

    def home_screen(self) -> str:
        return "main_menu"

    def idle_default(self) -> bool:
        return False

    def theme_gates(self) -> bool:
        return True


class AndroidProfile(AppProfile):
    id = "android"

    def intro_cta(self) -> str:
        return CTA_ANDROID


class KioskProfile:
    id = "kiosk"

    def map_unlock_free(self) -> bool:
        return True

    def focus_invite_after_complete(self) -> bool:
        return False

    def demo_enabled(self) -> bool:
        return True

    def intro_attributions(self) -> bool:
        return True

    def intro_cta(self) -> str:
        return CTA_KIOSK

    def home_screen(self) -> str:
        return "intro"

    def idle_default(self) -> bool:
        return True

    def theme_gates(self) -> bool:
        return False


def current_profile() -> BuildProfile:
    """``KRL_BUILD`` wins; otherwise ``KRL_KIOSK=1`` → kiosk, else web."""
    import runtime_settings as rs

    raw = (os.environ.get("KRL_BUILD") or "").strip().lower()
    if raw == "kiosk":
        return KioskProfile()
    if raw == "android":
        return AndroidProfile()
    if raw == "web":
        return AppProfile()
    if raw:
        raise ValueError(f"Unknown KRL_BUILD: {raw!r}")
    if rs.KRL_KIOSK:
        return KioskProfile()
    return AppProfile()


def app_profile() -> BuildProfile:
    """Running app's profile, or ``current_profile()`` before ``build()``."""
    from kivy.app import App

    app = App.get_running_app()
    profile = getattr(app, "profile", None) if app is not None else None
    if profile is not None:
        return profile
    return current_profile()
