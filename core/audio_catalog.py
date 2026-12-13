"""Which clip to play. Starting the player stays in the Kivy shell."""

import os

# entity_type (registry / JSON) → folder under assets/audio/
AUDIO_FOLDER = {
    "animal": "animals",
    "food": "food",
    "home": "home",
    "baby": "baby",
}

# Prefer formats that PulseAudio plays reliably.
# MHKK source mp3 often fails; import script converts to ogg.
AUDIO_EXTS = (".ogg", ".wav", ".mp3")

# Gap used when a clip is missing and the screen already continued.
MISSING_CLIP_GAP = 0.05


def audio_folder(entity_type: str) -> str:
    return AUDIO_FOLDER.get(entity_type, entity_type)


def resolve_clip(audio_dir: str, category: str, entity_id: str) -> str | None:
    if not category or not entity_id:
        return None
    base = os.path.join(audio_dir, category, entity_id)
    for ext in AUDIO_EXTS:
        path = base + ext
        if os.path.isfile(path):
            return path
    return None


def available_phrase_ids(audio_dir: str, phrase_ids) -> list:
    return [
        pid
        for pid in phrase_ids
        if resolve_clip(audio_dir, "phrases", pid) is not None
    ]
