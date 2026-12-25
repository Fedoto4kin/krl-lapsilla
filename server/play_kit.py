"""Shared helpers for web game sessions. Rules stay in core."""

from __future__ import annotations

import os
import random

from core.audio_catalog import audio_folder, available_phrase_ids, resolve_clip
from core.paths import ASSETS_DIR, CONFIGS_DIR, load_config, load_data
from core.play_mode import load_mode, writes_progress
from core.profile import current_profile
from core.progress_service import ProgressService
from core.registry import ENTITY_FILES

from server.catalog import image_url, map_button, map_payload, theme_is_open
from server.sessions import mode_path


class PlayError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(message)


def audio_dir() -> str:
    return os.path.join(ASSETS_DIR, "audio")


def clip_url(category: str, entity_id: str) -> str | None:
    path = resolve_clip(audio_dir(), category, entity_id)
    if not path:
        return None
    rel = os.path.relpath(path, ASSETS_DIR).replace(os.sep, "/")
    return "/assets/" + rel


def has_clip(entity_type: str, entity_id: str) -> bool:
    return resolve_clip(audio_dir(), audio_folder(entity_type), entity_id) is not None


def phrase_url(pool) -> str | None:
    ready = available_phrase_ids(audio_dir(), pool)
    if not ready:
        return None
    return clip_url("phrases", random.choice(ready))


def entities() -> dict:
    return {key: load_data(filename) for key, filename in ENTITY_FILES.items()}


def card(pool: dict, entity_type: str, entity_id: str) -> dict:
    data = (pool.get(entity_type) or {}).get(entity_id) or {}
    audio = clip_url(audio_folder(entity_type), entity_id)
    return {
        "id": entity_id,
        "krl": data.get("krl") or "",
        "image": image_url(data.get("image") or ""),
        "audio": audio,
        "muted": audio is None,
    }


def game_config(rel: str) -> dict:
    if not isinstance(rel, str) or not rel.endswith(".json"):
        raise PlayError(400, "bad config")
    parts = rel.split("/")
    if parts[0] != "games" or ".." in parts:
        raise PlayError(400, "bad config")
    path = os.path.join(CONFIGS_DIR, rel)
    if not os.path.isfile(path):
        raise PlayError(400, "unknown game")
    return load_config(rel)


def require_ids(body: dict, *keys: str) -> None:
    if not isinstance(body, dict):
        raise PlayError(400, "expected an object")
    missing = [
        key
        for key in keys
        if not isinstance(body.get(key), str) or not body.get(key)
    ]
    if missing:
        raise PlayError(400, ", ".join(missing) + " required")


def session_mode(sid: str) -> str | None:
    return load_mode(mode_path(sid))


def mark_started(sid: str, progress: ProgressService, map_id: str, node_id: str) -> None:
    if writes_progress(current_profile(), session_mode(sid)):
        progress.mark_started(map_id, node_id)


def mark_done(sid: str, progress: ProgressService, map_id: str, node_id: str) -> None:
    if writes_progress(current_profile(), session_mode(sid)):
        progress.mark_done(map_id, node_id)


def require_node(
    progress: ProgressService,
    map_id: str,
    node_id: str,
    action: str,
    *,
    config: str | None = None,
    sid: str | None = None,
) -> dict:
    mode = session_mode(sid) if sid else None
    if not theme_is_open(progress, map_id, mode):
        raise PlayError(403, "theme is closed")
    payload = map_payload(progress, map_id, mode)
    if payload is None:
        raise PlayError(404, "unknown map")
    for node in payload["nodes"]:
        if node["id"] != node_id:
            continue
        if node.get("action") != action:
            raise PlayError(400, "wrong action")
        if config is not None and node.get("config") != config:
            raise PlayError(400, "config does not match the node")
        if not node.get("playable"):
            raise PlayError(403, "node is closed")
        button = map_button(map_id, node_id)
        if button is None:
            raise PlayError(404, "unknown node")
        return button
    raise PlayError(404, "unknown node")
