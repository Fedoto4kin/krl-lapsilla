import os
import random
import shutil
import subprocess

from kivy.clock import Clock


# entity_type (registry / JSON) → folder under assets/audio/
AUDIO_FOLDER = {
    "animal": "animals",
    "food": "food",
    "home": "home",
    "baby": "baby",
}

# Prefer formats that PulseAudio plays reliably.
# MHKK source mp3 often fails; import script converts to ogg.
_AUDIO_EXTS = (".ogg", ".wav", ".mp3")


def audio_folder(entity_type: str) -> str:
    return AUDIO_FOLDER.get(entity_type, entity_type)


def _which_player():
    """Return (argv_prefix, needs_duration_probe) for external playback."""
    if shutil.which("paplay"):
        return ["paplay"], True
    if shutil.which("ffplay"):
        return ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"], False
    return None, False


class AudioService:
    """Playback via system audio (paplay/ffplay) — reliable on PulseAudio.

    Kivy SoundLoader/SDL2 often reports play without audible output here;
    external players match what `paplay file.ogg` does in the shell.

    Convention: assets/audio/{category}/{entity_id}.ogg|.wav|.mp3
    Missing files → on_complete after PLACEHOLDER_DURATION.
    """

    PLACEHOLDER_DURATION = 0.85

    def __init__(self, assets_dir: str):
        self.assets_dir = assets_dir
        self.audio_dir = os.path.join(assets_dir, "audio")
        self._proc = None
        self._complete_ev = None
        self._poll_ev = None
        self._player_prefix, _ = _which_player()

    def resolve(self, category: str, entity_id: str):
        if not category or not entity_id:
            return None
        base = os.path.join(self.audio_dir, category, entity_id)
        for ext in _AUDIO_EXTS:
            path = base + ext
            if os.path.isfile(path):
                return path
        return None

    def has(self, category: str, entity_id: str) -> bool:
        return self.resolve(category, entity_id) is not None

    def has_phrase(self, phrase_id: str) -> bool:
        return self.resolve_phrase(phrase_id) is not None

    def resolve_phrase(self, phrase_id: str):
        return self.resolve("phrases", phrase_id)

    def play(self, path=None, on_complete=None, placeholder_duration=None):
        self.stop()

        hold = (
            placeholder_duration
            if placeholder_duration is not None
            else self.PLACEHOLDER_DURATION
        )

        finished = {"done": False}

        def _finish(_dt=None):
            if finished["done"]:
                return
            finished["done"] = True
            self._complete_ev = None
            if self._poll_ev is not None:
                self._poll_ev.cancel()
                self._poll_ev = None
            proc = self._proc
            self._proc = None
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
            if on_complete:
                try:
                    on_complete()
                except Exception:
                    pass

        if not path or not os.path.isfile(path) or not self._player_prefix:
            self._complete_ev = Clock.schedule_once(_finish, hold)
            return

        try:
            self._proc = subprocess.Popen(
                self._player_prefix + [path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            self._complete_ev = Clock.schedule_once(_finish, hold)
            return

        def _poll(_dt=None):
            proc = self._proc
            if proc is None:
                return False
            if proc.poll() is not None:
                _finish()
                return False
            return True

        # Complete as soon as paplay exits (no ffprobe delay on the hot path)
        self._poll_ev = Clock.schedule_interval(_poll, 0.05)
        self._complete_ev = Clock.schedule_once(_finish, 12.0)  # safety cap

    def play_entity(self, category: str, entity_id: str, on_complete=None,
                    placeholder_duration=None):
        self.play(
            self.resolve(category, entity_id),
            on_complete=on_complete,
            placeholder_duration=placeholder_duration,
        )

    def play_phrase(self, phrase_id: str, on_complete=None,
                    placeholder_duration=None):
        self.play(
            self.resolve_phrase(phrase_id),
            on_complete=on_complete,
            placeholder_duration=placeholder_duration,
        )

    def available_phrases(self, phrase_ids):
        return [pid for pid in phrase_ids if self.has_phrase(pid)]

    def play_random_phrase(self, phrase_ids, on_complete=None,
                           placeholder_duration=None):
        """Play one available phrase from *phrase_ids* (uniform random)."""
        pool = self.available_phrases(phrase_ids)
        if not pool:
            self.play(
                None,
                on_complete=on_complete,
                placeholder_duration=placeholder_duration,
            )
            return None
        chosen = random.choice(pool)
        self.play_phrase(
            chosen,
            on_complete=on_complete,
            placeholder_duration=placeholder_duration,
        )
        return chosen

    def stop(self):
        if self._complete_ev is not None:
            self._complete_ev.cancel()
            self._complete_ev = None
        if self._poll_ev is not None:
            self._poll_ev.cancel()
            self._poll_ev = None
        proc = self._proc
        self._proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                proc.wait(timeout=0.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
