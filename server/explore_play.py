"""Explore session: voiced pairs must be opened before the node is done."""

from __future__ import annotations

from core.explore_service import ExploreService
from core.paths import load_data
from core.progress_service import ProgressService
from core.registry import RELATION_MAP

from server.play_kit import (
    PlayError,
    card,
    entities,
    has_clip,
    mark_done,
    mark_started,
    require_ids,
    require_node,
)

_RUNS: dict[str, "ExploreRun"] = {}


class ExploreRun:
    def __init__(self, map_id: str, node_id: str, required: set[str]):
        self.map_id = map_id
        self.node_id = node_id
        self.required = required


def clear_runs() -> None:
    _RUNS.clear()


def drop_run(sid: str) -> None:
    _RUNS.pop(sid, None)


def start_explore(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "map_id", "node_id")
    map_id = body["map_id"]
    node_id = body["node_id"]
    button = require_node(progress, map_id, node_id, "explore", sid=sid)
    relation_key = button.get("relation_key")
    entity_type = button.get("entity_type") or "animal"
    if relation_key not in RELATION_MAP:
        raise PlayError(400, "unknown relation")
    subject_type, related_type = RELATION_MAP[relation_key]
    if entity_type != subject_type:
        raise PlayError(400, "entity type does not match relation")
    pool = entities()
    service = ExploreService(
        entities=pool[subject_type],
        relations=load_data("relation.json"),
        relation_key=relation_key,
        related_entities=pool[related_type],
    )
    voiced = []
    muted = []
    required: set[str] = set()
    for pair in service.get_pairs():
        front_ok = has_clip(subject_type, pair["key"])
        back_ok = has_clip(related_type, pair["related_key"])
        item = {
            "id": pair["key"],
            "front": card(pool, subject_type, pair["key"]),
            "back": card(pool, related_type, pair["related_key"]),
            "locked": not (front_ok and back_ok),
        }
        if front_ok and back_ok:
            voiced.append(item)
            required.add(pair["key"])
        else:
            muted.append(item)
    mark_started(sid, progress, map_id, node_id)
    _RUNS[sid] = ExploreRun(map_id, node_id, required)
    return {"cards": voiced + muted, "required": len(required)}


def complete_explore(sid: str, progress: ProgressService, body: dict) -> dict:
    if not isinstance(body, dict):
        raise PlayError(400, "expected an object")
    opened = body.get("opened")
    if not isinstance(opened, list) or not all(
        isinstance(item, str) for item in opened
    ):
        raise PlayError(400, "opened must be a list of ids")
    run = _RUNS.get(sid)
    if run is None:
        raise PlayError(409, "no explore")
    if not run.required.issubset(set(opened)):
        raise PlayError(400, "not all cards opened")
    mark_done(sid, progress, run.map_id, run.node_id)
    drop_run(sid)
    return {"done": True}
