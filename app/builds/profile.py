"""Product rules per build. Screens ask the profile; they do not compare env flags.

The rules live in ``core.profile``. This module only looks up the running
Kivy app, which the core must not import.
"""

from __future__ import annotations

import _repo  # noqa: F401

from core.profile import (  # noqa: E402
    AndroidProfile,
    AppProfile,
    BuildProfile,
    KioskProfile,
    current_profile,
)

__all__ = [
    "AndroidProfile",
    "AppProfile",
    "BuildProfile",
    "KioskProfile",
    "app_profile",
    "current_profile",
]


def app_profile() -> BuildProfile:
    """Running app's profile, or ``current_profile()`` before ``build()``."""
    from kivy.app import App

    app = App.get_running_app()
    profile = getattr(app, "profile", None) if app is not None else None
    if profile is not None:
        return profile
    return current_profile()
