"""One drag-feed round per cookie. Mapping stays on the server."""

from __future__ import annotations

from core.drag_feed_service import (
    DIRECTION_RELATED_ONTO_SUBJECT,
    DIRECTION_SUBJECT_ONTO_RELATED,
    DragFeedService,
)
from core.paths import load_data
from core.phrases import PRAISE_PHRASES, WRONG_PHRASES
from core.progress_service import ProgressService
from core.registry import RELATION_MAP

from server.play_kit import (
    PlayError,
    card,
    entities,
    game_config,
    has_clip,
    mark_done,
    mark_started,
    phrase_url,
    require_ids,
    require_node,
)

_RUNS: dict[str, "DragRun"] = {}


class DragRun:
    def __init__(self, service, map_id, node_id, cfg, current):
        self.service = service
        self.map_id = map_id
        self.node_id = node_id
        self.cfg = cfg
        self.current = current
        self.placed: set[str] = set()


def clear_runs() -> None:
    _RUNS.clear()


def drop_run(sid: str) -> None:
    _RUNS.pop(sid, None)


def _direction(cfg: dict) -> str:
    raw = cfg.get("direction") or DIRECTION_RELATED_ONTO_SUBJECT
    if raw not in (
        DIRECTION_RELATED_ONTO_SUBJECT,
        DIRECTION_SUBJECT_ONTO_RELATED,
    ):
        raise PlayError(400, "unknown drag direction")
    return raw


def _types(cfg: dict, direction: str) -> tuple[str, str]:
    relation_key = cfg["relation_key"]
    subject_type, related_type = RELATION_MAP[relation_key]
    if direction == DIRECTION_RELATED_ONTO_SUBJECT:
        return related_type, subject_type
    return subject_type, related_type


def _build_service(cfg: dict) -> DragFeedService:
    relation_key = cfg["relation_key"]
    if relation_key not in RELATION_MAP:
        raise PlayError(400, "unknown relation")
    pool = entities()
    subject_type, related_type = RELATION_MAP[relation_key]
    hides = load_data("match_hide.json").get(relation_key) or []
    service = DragFeedService(
        subject_entities=pool[subject_type],
        related_entities=pool[related_type],
        relations=load_data("relation.json"),
        relation_key=relation_key,
        hides=hides,
    )
    service.filter_voiced(
        has_subject=lambda eid: has_clip(subject_type, eid),
        has_related=lambda eid: has_clip(related_type, eid),
    )
    return service


def _public_round(run: DragRun) -> dict:
    rnd = run.current
    direction = _direction(run.cfg)
    piece_type, target_type = _types(run.cfg, direction)
    pool = entities()
    return {
        "progress": rnd["progress"],
        "direction": direction,
        "pieces": [card(pool, piece_type, item) for item in rnd["foods"]],
        "targets": [card(pool, target_type, item) for item in rnd["targets"]],
        "placed": sorted(run.placed),
    }


def start_drag(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "config", "map_id", "node_id")
    require_node(
        progress,
        body["map_id"],
        body["node_id"],
        "drag_feed",
        config=body["config"],
        sid=sid,
    )
    cfg = game_config(body["config"])
    service = _build_service(cfg)
    direction = _direction(cfg)
    current = service.new_round(
        targets_count=int(cfg.get("targets_count") or 2),
        draggables_count=int(cfg.get("draggables_count") or 3),
        direction=direction,
    )
    if current is None:
        raise PlayError(400, "no rounds")
    mark_started(sid, progress, body["map_id"], body["node_id"])
    run = DragRun(service, body["map_id"], body["node_id"], cfg, current)
    _RUNS[sid] = run
    return {"round": _public_round(run)}


def drop_piece(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "piece_id", "target_id")
    run = _RUNS.get(sid)
    if run is None or run.current is None:
        raise PlayError(409, "no drag")
    piece_id = body["piece_id"]
    target_id = body["target_id"]
    if piece_id not in run.current["foods"]:
        raise PlayError(400, "unknown piece")
    if target_id not in run.current["targets"]:
        raise PlayError(400, "unknown target")
    if target_id in run.placed:
        raise PlayError(400, "target already filled")
    expected = run.current["mapping"].get(target_id)
    if piece_id != expected:
        phrase = phrase_url(WRONG_PHRASES)
        return {
            "ok": False,
            "audio": [phrase] if phrase else [],
            "round_done": False,
            "finished": False,
            "round": None,
        }
    run.placed.add(target_id)
    praise = phrase_url(PRAISE_PHRASES)
    audio = [praise] if praise else []
    if len(run.placed) < len(run.current["mapping"]):
        return {
            "ok": True,
            "audio": audio,
            "round_done": False,
            "finished": False,
            "round": None,
        }
    direction = _direction(run.cfg)
    nxt = run.service.new_round(
        targets_count=int(run.cfg.get("targets_count") or 2),
        draggables_count=int(run.cfg.get("draggables_count") or 3),
        direction=direction,
    )
    if nxt is None:
        mark_done(sid, progress, run.map_id, run.node_id)
        drop_run(sid)
        return {
            "ok": True,
            "audio": audio,
            "round_done": True,
            "finished": True,
            "round": None,
        }
    run.current = nxt
    run.placed = set()
    return {
        "ok": True,
        "audio": audio,
        "round_done": True,
        "finished": False,
        "round": _public_round(run),
    }
