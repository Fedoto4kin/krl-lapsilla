import os

from kivy.clock import Clock

from widgets.ui_style import UIStyle


class AudioService:
    """Playback stub. Real SoundLoader wiring comes when audio assets are wired.

    Convention (future): assets/audio/{category}/{entity_id}.wav|.ogg
    Until files exist, on_complete fires after placeholder_duration.
    """

    def __init__(self, assets_dir: str):
        self.assets_dir = assets_dir
        self.audio_dir = os.path.join(assets_dir, "audio")
        self._current = None
        self._complete_ev = None

    def resolve(self, category: str, entity_id: str):
        """Return first existing file path for entity, or None."""
        if not category or not entity_id:
            return None
        base = os.path.join(self.audio_dir, category, entity_id)
        for ext in (".wav", ".ogg", ".mp3"):
            path = base + ext
            if os.path.isfile(path):
                return path
        return None

    def play(self, path=None, on_complete=None, placeholder_duration=None):
        """Play file if present; otherwise wait placeholder_duration then complete.

        TODO: SoundLoader; on_complete after real length when file plays.
        """
        self.stop()

        def _done(_dt=None):
            self._complete_ev = None
            if on_complete:
                on_complete()

        hold = (
            placeholder_duration
            if placeholder_duration is not None
            else UIStyle.AUDIO_PLACEHOLDER_DURATION
        )

        if not path or not os.path.isfile(path):
            self._complete_ev = Clock.schedule_once(_done, hold)
            return

        # Placeholder until real playback: still use hold as stand-in duration.
        self._complete_ev = Clock.schedule_once(_done, hold)

    def play_entity(self, category: str, entity_id: str, on_complete=None,
                    placeholder_duration=None):
        self.play(
            self.resolve(category, entity_id),
            on_complete=on_complete,
            placeholder_duration=placeholder_duration,
        )

    def stop(self):
        if self._complete_ev is not None:
            self._complete_ev.cancel()
            self._complete_ev = None
        self._current = None
