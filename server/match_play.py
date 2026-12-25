"""One in-memory match per cookie. The correct id never leaves this module."""

from __future__ import annotations

import os
import random

from core.audio_catalog import audio_folder, available_phrase_ids, resolve_clip
from core.match_service import MatchService
from core.paths import ASSETS_DIR, CONFIGS_DIR, load_config, load_data
from core.phrases import PRAISE_PHRASES, WRONG_PHRASES
from core.progress_service import ProgressService
from core.registry import ENTITY_FILES, RELATION_MAP

from server.catalog import image_url, map_payload
from server.play_kit import PlayError

_RUNS: dict[str, "MatchRun"] = {}


class MatchRun:
    def __init__(self, service, progress_ctx, types, options_count, current):
        self.service = service
        self.map_id = progress_ctx[0]
        self.node_id = progress_ctx[1]
        self.entity_type = types[0]
        self.option_type = types[1]
        self.options_count = options_count
        self.current = current


def clear_runs() -> None:
    _RUNS.clear()


def drop_run(sid: str) -> None:
    _RUNS.pop(sid, None)


def _audio_dir() -> str:
    return os.path.join(ASSETS_DIR, "audio")


def _clip_url(category: str, entity_id: str) -> str | None:
    path = resolve_clip(_audio_dir(), category, entity_id)
    if not path:
        return None
    rel = os.path.relpath(path, ASSETS_DIR).replace(os.sep, "/")
    return "/assets/" + rel


def _entities() -> dict:
    return {key: load_data(filename) for key, filename in ENTITY_FILES.items()}


def _card(entities: dict, entity_type: str, entity_id: str) -> dict:
    data = (entities.get(entity_type) or {}).get(entity_id) or {}
    return {
        "id": entity_id,
        "krl": data.get("krl") or "",
        "image": image_url(data.get("image") or ""),
        "audio": _clip_url(audio_folder(entity_type), entity_id),
    }


def _public_round(run: MatchRun, entities: dict) -> dict:
    rnd = run.current
    return {
        "progress": rnd["progress"],
        "subject": _card(entities, run.entity_type, rnd["entity"]),
        "options": [
            _card(entities, run.option_type, option_id) for option_id in rnd["options"]
        ],
    }


def _game_config(rel: str) -> dict:
    if not isinstance(rel, str) or not rel.endswith(".json"):
        raise PlayError(400, "bad config")
    parts = rel.split("/")
    if parts[0] != "games" or ".." in parts:
        raise PlayError(400, "bad config")
    path = os.path.join(CONFIGS_DIR, rel)
    if not os.path.isfile(path):
        raise PlayError(400, "unknown game")
    return load_config(rel)


def _direction(relation_key: str, entity_type: str, option_type: str) -> str:
    subject_type, related_type = RELATION_MAP[relation_key]
    if entity_type == subject_type and option_type == related_type:
        return "forward"
    if entity_type == related_type and option_type == subject_type:
        return "reverse"
    raise PlayError(
        400,
        f"entity types do not match relation {relation_key}",
    )


def _node(map_id: str, node_id: str, config: str, progress: ProgressService) -> dict:
    payload = map_payload(progress, map_id)
    if payload is None:
        raise PlayError(404, "unknown map")
    for node in payload["nodes"]:
        if node["id"] == node_id:
            if node.get("config") != config:
                raise PlayError(400, "config does not match the node")
            if node.get("action") != "match":
                raise PlayError(400, "not a match")
            if not node.get("playable"):
                raise PlayError(403, "node is closed")
            return node
    raise PlayError(404, "unknown node")


def _build_service(cfg: dict) -> MatchService:
    relation_key = cfg["relation_key"]
    if relation_key not in RELATION_MAP:
        raise PlayError(400, "unknown relation")
    entities = _entities()
    subject_type, related_type = RELATION_MAP[relation_key]
    hides = (load_data("match_hide.json").get(relation_key) or [])
    service = MatchService(
        subject_entities=entities[subject_type],
        related_entities=entities[related_type],
        relations=load_data("relation.json"),
        relation_key=relation_key,
        direction=_direction(relation_key, cfg["entity_type"], cfg["option_type"]),
        hides=hides,
    )
    audio = _audio_dir()

    def has(kind: str, entity_id: str) -> bool:
        return resolve_clip(audio, audio_folder(kind), entity_id) is not None

    service.filter_voiced(
        has_subject=lambda eid: has(subject_type, eid),
        has_related=lambda eid: has(related_type, eid),
    )
    return service


def _phrase_url(pool) -> str | None:
    ready = available_phrase_ids(_audio_dir(), pool)
    if not ready:
        return None
    return _clip_url("phrases", random.choice(ready))


def start_match(sid: str, progress: ProgressService, body: dict) -> dict:
    if not isinstance(body, dict):
        raise PlayError(400, "expected an object")
    config = body.get("config")
    map_id = body.get("map_id")
    node_id = body.get("node_id")
    if not all(isinstance(item, str) and item for item in (config, map_id, node_id)):
        raise PlayError(400, "config, map_id and node_id are required")
    _node(map_id, node_id, config, progress)
    cfg = _game_config(config)
    service = _build_service(cfg)
    options_count = int(cfg.get("options_count") or 3)
    current = service.new_round(options_count=options_count)
    if current is None:
        raise PlayError(400, "no rounds")
    progress.mark_started(map_id, node_id)
    run = MatchRun(
        service,
        (map_id, node_id),
        (cfg["entity_type"], cfg["option_type"]),
        options_count,
        current,
    )
    _RUNS[sid] = run
    return {"round": _public_round(run, _entities())}


def answer_match(sid: str, progress: ProgressService, body: dict) -> dict:
    if not isinstance(body, dict):
        raise PlayError(400, "expected an object")
    option_id = body.get("option_id")
    if not isinstance(option_id, str) or not option_id:
        raise PlayError(400, "option_id is required")
    run = _RUNS.get(sid)
    if run is None or run.current is None:
        raise PlayError(409, "no match")
    if option_id not in run.current["options"]:
        raise PlayError(400, "unknown option")
    entities = _entities()
    correct = option_id == run.current["correct"]
    if correct:
        audio = [
            url
            for url in (
                _clip_url(audio_folder(run.option_type), option_id),
                _phrase_url(PRAISE_PHRASES),
            )
            if url
        ]
        nxt = run.service.new_round(options_count=run.options_count)
        finished = nxt is None
        if finished:
            progress.mark_done(run.map_id, run.node_id)
            drop_run(sid)
            return {
                "ok": True,
                "audio": audio,
                "flip": None,
                "finished": True,
                "round": None,
            }
        run.current = nxt
        return {
            "ok": True,
            "audio": audio,
            "flip": None,
            "finished": False,
            "round": _public_round(run, entities),
        }
    partner_id = run.service.counterpart_for_wrong(option_id)
    flip = None
    if partner_id and partner_id in (entities.get(run.entity_type) or {}):
        flip = _card(entities, run.entity_type, partner_id)
    phrase = _phrase_url(WRONG_PHRASES)
    return {
        "ok": False,
        "audio": [phrase] if phrase else [],
        "flip": flip,
        "finished": False,
        "round": None,
    }
