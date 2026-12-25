"""BuildProfile: kiosk / web / android rules and env selection."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from builds.profile import (  # noqa: E402
    AndroidProfile,
    AppProfile,
    KioskProfile,
    current_profile,
)
from core.play_mode import (  # noqa: E402
    MODE_JOURNEY,
    MODE_OVERVIEW,
    PROGRESS_FILE_DEFAULT,
    PROGRESS_FILE_OVERVIEW,
    progress_filename,
    unlock_free,
    uses_play_modes,
    writes_progress,
)


def _reload_settings():
    import runtime_settings

    return importlib.reload(runtime_settings)


class BuildProfileMatrixTests(unittest.TestCase):
    def test_kiosk_rules(self):
        profile = KioskProfile()
        self.assertEqual(profile.id, "kiosk")
        self.assertTrue(profile.map_unlock_free())
        self.assertFalse(profile.focus_invite_after_complete())
        self.assertTrue(profile.demo_enabled())
        self.assertTrue(profile.intro_attributions())
        self.assertEqual(profile.intro_cta(), "Коснитесь экрана")
        self.assertEqual(profile.home_screen(), "intro")
        self.assertTrue(profile.idle_default())
        self.assertFalse(profile.theme_gates())

    def test_web_rules(self):
        profile = AppProfile()
        self.assertEqual(profile.id, "web")
        self.assertFalse(profile.map_unlock_free())
        self.assertTrue(profile.focus_invite_after_complete())
        self.assertFalse(profile.demo_enabled())
        self.assertFalse(profile.intro_attributions())
        self.assertEqual(profile.intro_cta(), "Нажмите, чтобы начать")
        self.assertEqual(profile.home_screen(), "main_menu")
        self.assertFalse(profile.idle_default())
        self.assertTrue(profile.theme_gates())

    def test_android_overrides_only_cta(self):
        profile = AndroidProfile()
        web = AppProfile()
        self.assertEqual(profile.id, "android")
        self.assertEqual(profile.intro_cta(), "Коснитесь, чтобы начать")
        self.assertEqual(profile.map_unlock_free(), web.map_unlock_free())
        self.assertEqual(
            profile.focus_invite_after_complete(),
            web.focus_invite_after_complete(),
        )
        self.assertEqual(profile.demo_enabled(), web.demo_enabled())
        self.assertEqual(profile.home_screen(), web.home_screen())
        self.assertEqual(profile.idle_default(), web.idle_default())
        self.assertEqual(profile.theme_gates(), web.theme_gates())
        self.assertIsInstance(profile, AppProfile)

    def test_play_modes_only_on_web_and_android(self):
        kiosk = KioskProfile()
        web = AppProfile()
        android = AndroidProfile()
        self.assertFalse(uses_play_modes(kiosk))
        self.assertTrue(uses_play_modes(web))
        self.assertTrue(uses_play_modes(android))
        self.assertTrue(unlock_free(kiosk, None))
        self.assertFalse(unlock_free(web, MODE_JOURNEY))
        self.assertTrue(unlock_free(web, MODE_OVERVIEW))
        self.assertTrue(writes_progress(kiosk, MODE_OVERVIEW))
        self.assertTrue(writes_progress(web, MODE_JOURNEY))
        self.assertTrue(writes_progress(web, MODE_OVERVIEW))
        self.assertEqual(
            progress_filename(kiosk, MODE_OVERVIEW), PROGRESS_FILE_DEFAULT
        )
        self.assertEqual(
            progress_filename(web, None), PROGRESS_FILE_DEFAULT
        )
        self.assertEqual(
            progress_filename(web, MODE_JOURNEY), PROGRESS_FILE_DEFAULT
        )
        self.assertEqual(
            progress_filename(web, MODE_OVERVIEW), PROGRESS_FILE_OVERVIEW
        )
        self.assertEqual(
            progress_filename(android, MODE_OVERVIEW), PROGRESS_FILE_OVERVIEW
        )


class CurrentProfileTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("KRL_BUILD", None)
        os.environ.pop("KRL_KIOSK", None)
        _reload_settings()

    def test_default_is_web(self):
        os.environ.pop("KRL_BUILD", None)
        os.environ.pop("KRL_KIOSK", None)
        _reload_settings()
        self.assertEqual(current_profile().id, "web")

    def test_kiosk_flag_without_build(self):
        os.environ.pop("KRL_BUILD", None)
        os.environ["KRL_KIOSK"] = "1"
        _reload_settings()
        self.assertEqual(current_profile().id, "kiosk")

    def test_build_env_wins_over_kiosk_flag(self):
        os.environ["KRL_KIOSK"] = "1"
        os.environ["KRL_BUILD"] = "android"
        _reload_settings()
        self.assertEqual(current_profile().id, "android")

    def test_build_names(self):
        os.environ.pop("KRL_KIOSK", None)
        for name in ("kiosk", "web", "android"):
            os.environ["KRL_BUILD"] = name
            _reload_settings()
            self.assertEqual(current_profile().id, name)

    def test_unknown_build_raises(self):
        os.environ["KRL_BUILD"] = "ios"
        _reload_settings()
        with self.assertRaises(ValueError):
            current_profile()


if __name__ == "__main__":
    unittest.main()
