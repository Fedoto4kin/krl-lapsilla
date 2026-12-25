"""Journey vs overview for web/android. Kiosk ignores the stored mode."""

from __future__ import annotations

import json
import os

from core.theme_trail import theme_done

MODE_JOURNEY = "journey"
MODE_OVERVIEW = "overview"
VALID_MODES = frozenset({MODE_JOURNEY, MODE_OVERVIEW})

PROGRESS_FILE_DEFAULT = "map_progress.json"
PROGRESS_FILE_OVERVIEW = "map_progress_overview.json"


def normalize_mode(value) -> str | None:
    if isinstance(value, str) and value in VALID_MODES:
        return value
    return None


def load_mode(path: str) -> str | None:
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(raw, dict):
        return normalize_mode(raw.get("mode"))
    return normalize_mode(raw)


def save_mode(path: str, mode: str) -> str:
    chosen = normalize_mode(mode)
    if chosen is None:
        raise ValueError(f"Unknown play mode: {mode!r}")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump({"mode": chosen}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)
    return chosen


def uses_play_modes(profile) -> bool:
    """Web and android pick Journey or Overview. Kiosk stays free."""
    return bool(profile.theme_gates())


def unlock_free(profile, mode: str | None) -> bool:
    if profile.map_unlock_free():
        return True
    return mode == MODE_OVERVIEW


def writes_progress(profile, mode: str | None) -> bool:
    """Every play mode persists progress (like kiosk), even when unlocked."""
    return True


def progress_filename(profile, mode: str | None) -> str:
    """Filename for the active progress store.

    Kiosk keeps a single store. Web and android keep Journey and Open Map
    in separate files so switching modes never mixes or resets the other trail.
    """
    if uses_play_modes(profile) and mode == MODE_OVERVIEW:
        return PROGRESS_FILE_OVERVIEW
    return PROGRESS_FILE_DEFAULT


def theme_open(progress, mode: str | None, map_id: str | None, rows: list, profile) -> bool:
    """Whether the main-menu card for ``map_id`` may open.

    Kiosk and overview: every theme. Journey: first theme, then the next
    only after the previous trail is fully done.
    """
    if not map_id:
        return False
    if not uses_play_modes(profile) or mode == MODE_OVERVIEW:
        return True
    ids = [row.get("map_id") for row in rows]
    if map_id not in ids:
        return False
    index = ids.index(map_id)
    if index == 0:
        return True
    previous = rows[index - 1]
    return theme_done(progress, previous.get("map_id"), previous.get("node_ids") or [])
