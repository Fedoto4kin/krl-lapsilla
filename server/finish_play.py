"""Finale session: assemble, settle, or memory. Mapping stays on the server."""

from __future__ import annotations

import random

from core.audio_catalog import audio_folder
from core.pair_review_service import (
    MODE_ASSEMBLE,
    MODE_MEMORY,
    MODE_SETTLE,
    PairReviewService,
    correct_join_audio_steps,
    join_is_correct,
    memory_deck,
    memory_faces_match,
    memory_first_open_audio_steps,
    memory_second_flip_audio,
    page_done_audio_steps,
    settle_prompt_audio_steps,
    validate_finish_config,
    wrong_join_audio_steps,
)
from core.paths import load_data
from core.phrases import PRAISE_PHRASES, WRONG_PHRASES
from core.progress_service import ProgressService
from core.registry import RELATION_MAP

from server.play_kit import (
    PlayError,
    card,
    clip_url,
    entities,
    game_config,
    has_clip,
    mark_done,
    mark_started,
    phrase_url,
    require_ids,
    require_node,
)

_RUNS: dict[str, "FinishRun"] = {}


class FinishRun:
    def __init__(self, service, map_id, node_id, cfg, mode, current):
        self.service = service
        self.map_id = map_id
        self.node_id = node_id
        self.cfg = cfg
        self.mode = mode
        self.current = current
        self.placed: set[str] = set()
        self.deck: list[dict] = []
        self.open_id: str | None = None
        self.matched: set[str] = set()
        self.piece_ids: list[str] = []
        self.target_ids: list[str] = []


def clear_runs() -> None:
    _RUNS.clear()


def drop_run(sid: str) -> None:
    _RUNS.pop(sid, None)


def _types(cfg: dict) -> tuple[str, str]:
    relation_key = cfg["relation_key"]
    if relation_key not in RELATION_MAP:
        raise PlayError(400, "unknown relation")
    return RELATION_MAP[relation_key]


def _build_service(cfg: dict) -> tuple[PairReviewService, str]:
    subject_type, related_type = _types(cfg)
    mode = validate_finish_config(cfg, subject_type, related_type)
    pool = entities()
    service = PairReviewService(
        subject_entities=pool[subject_type],
        related_entities=pool[related_type],
        relations=load_data("relation.json"),
        relation_key=cfg["relation_key"],
        batch_size=int(cfg.get("batch_size") or 3),
        hides=load_data("match_hide.json").get(cfg["relation_key"]) or [],
    )
    service.filter_voiced(
        has_subject=lambda eid: has_clip(subject_type, eid),
        has_related=lambda eid: has_clip(related_type, eid),
    )
    return service, mode


def _step_urls(steps, subject_type: str, related_type: str) -> list[str]:
    urls = []
    for kind, entity_id in steps:
        url = None
        if kind == "subject" and entity_id:
            url = clip_url(audio_folder(subject_type), entity_id)
        elif kind == "related" and entity_id:
            url = clip_url(audio_folder(related_type), entity_id)
        elif kind == "wrong_phrase":
            url = phrase_url(WRONG_PHRASES)
        elif kind == "praise":
            url = phrase_url(PRAISE_PHRASES)
        if url:
            urls.append(url)
    return urls


def _deal_round(run: FinishRun) -> None:
    rnd = run.current
    run.placed = set()
    run.open_id = None
    run.matched = set()
    run.deck = []
    if run.mode == MODE_ASSEMBLE:
        run.piece_ids = list(rnd["options"])
        run.target_ids = list(rnd["animals"])
        return
    if run.mode == MODE_SETTLE:
        tray = list(rnd["animals"])
        random.shuffle(tray)
        homes = [rnd["mapping"][animal] for animal in rnd["animals"]]
        random.shuffle(homes)
        run.piece_ids = tray
        run.target_ids = homes
        return
    specs = memory_deck(rnd["animals"], rnd["mapping"])
    random.shuffle(specs)
    run.deck = [{"id": f"m{index}", **spec} for index, spec in enumerate(specs)]
    run.piece_ids = []
    run.target_ids = []


def _prompt(run: FinishRun) -> dict | None:
    if run.mode != MODE_SETTLE:
        return None
    related_type = _types(run.cfg)[1]
    for animal_id in run.current["animals"]:
        if animal_id in run.placed:
            continue
        related_id = run.current["mapping"][animal_id]
        urls = _step_urls(
            settle_prompt_audio_steps(related_id),
            _types(run.cfg)[0],
            related_type,
        )
        return {
            "target_id": related_id,
            "audio": urls[0] if urls else None,
        }
    return None


def _public_round(run: FinishRun) -> dict:
    pool = entities()
    subject_type, related_type = _types(run.cfg)
    rnd = run.current
    body = {
        "progress": rnd["progress"],
        "mode": run.mode,
        "placed": sorted(run.placed),
        "prompt": _prompt(run),
    }
    if run.mode == MODE_ASSEMBLE:
        body["pieces"] = [
            card(pool, related_type, item) for item in run.piece_ids
        ]
        body["targets"] = [
            card(pool, subject_type, item) for item in run.target_ids
        ]
        return body
    if run.mode == MODE_SETTLE:
        body["pieces"] = [
            card(pool, subject_type, item) for item in run.piece_ids
        ]
        body["targets"] = [
            card(pool, related_type, item) for item in run.target_ids
        ]
        return body
    body["cards"] = [{"id": item["id"], "face": None} for item in run.deck]
    body["matched"] = sorted(run.matched)
    return body


def start_finish(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "config", "map_id", "node_id")
    require_node(
        progress,
        body["map_id"],
        body["node_id"],
        "pair_review",
        config=body["config"],
        sid=sid,
    )
    cfg = game_config(body["config"])
    try:
        service, mode = _build_service(cfg)
    except ValueError as exc:
        raise PlayError(400, str(exc)) from exc
    current = service.new_round(batch_size=int(cfg.get("batch_size") or 3))
    if current is None:
        raise PlayError(400, "no rounds")
    mark_started(sid, progress, body["map_id"], body["node_id"])
    run = FinishRun(
        service, body["map_id"], body["node_id"], cfg, mode, current
    )
    _deal_round(run)
    _RUNS[sid] = run
    return {"round": _public_round(run)}


def drop_finish(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "piece_id", "target_id")
    run = _RUNS.get(sid)
    if run is None or run.current is None:
        raise PlayError(409, "no finish")
    if run.mode == MODE_MEMORY:
        raise PlayError(400, "memory uses flip")
    piece_id = body["piece_id"]
    target_id = body["target_id"]
    subject_type, related_type = _types(run.cfg)
    mapping = run.current["mapping"]
    if run.mode == MODE_ASSEMBLE:
        if piece_id not in run.current["options"]:
            raise PlayError(400, "unknown piece")
        if target_id not in run.current["animals"]:
            raise PlayError(400, "unknown target")
        if target_id in run.placed:
            raise PlayError(400, "target already filled")
        ok = join_is_correct(mapping, target_id, piece_id)
        animal_id, related_id = target_id, piece_id
        place_key = target_id
    else:
        homes = {mapping[animal] for animal in run.current["animals"]}
        if piece_id not in run.current["animals"]:
            raise PlayError(400, "unknown piece")
        if target_id not in homes:
            raise PlayError(400, "unknown target")
        if piece_id in run.placed:
            raise PlayError(400, "piece already placed")
        filled = {mapping[animal] for animal in run.placed}
        if target_id in filled:
            raise PlayError(400, "target already filled")
        ok = mapping.get(piece_id) == target_id
        animal_id, related_id = piece_id, target_id
        place_key = piece_id
    if not ok:
        return {
            "ok": False,
            "audio": _step_urls(
                wrong_join_audio_steps(), subject_type, related_type
            ),
            "page_done": False,
            "finished": False,
            "round": None,
            "prompt": _prompt(run),
        }
    run.placed.add(place_key)
    audio = _step_urls(
        correct_join_audio_steps(animal_id, related_id),
        subject_type,
        related_type,
    )
    need = len(run.current["animals"])
    if len(run.placed) < need:
        return {
            "ok": True,
            "audio": audio,
            "page_done": False,
            "finished": False,
            "round": None,
            "prompt": _prompt(run),
        }
    extra, done = _advance_safe(run, progress, sid)
    audio.extend(extra.pop("page_audio"))
    extra.update({"ok": True, "audio": audio, "prompt": None})
    if done:
        drop_run(sid)
    return extra


def _advance_safe(run: FinishRun, progress: ProgressService, sid: str):
    nxt = run.service.new_round(batch_size=int(run.cfg.get("batch_size") or 3))
    praise = _step_urls(page_done_audio_steps(), *_types(run.cfg))
    if nxt is None:
        mark_done(sid, progress, run.map_id, run.node_id)
        return {
            "page_done": True,
            "finished": True,
            "round": None,
            "page_audio": praise,
        }, True
    run.current = nxt
    _deal_round(run)
    return {
        "page_done": True,
        "finished": False,
        "round": _public_round(run),
        "page_audio": praise,
    }, False


def _face(run: FinishRun, spec: dict) -> dict:
    pool = entities()
    subject_type, related_type = _types(run.cfg)
    kind = subject_type if spec["side"] == "subject" else related_type
    return card(pool, kind, spec["entity_id"])


def flip_finish(sid: str, progress: ProgressService, body: dict) -> dict:
    require_ids(body, "card_id")
    run = _RUNS.get(sid)
    if run is None or run.current is None:
        raise PlayError(409, "no finish")
    if run.mode != MODE_MEMORY:
        raise PlayError(400, "flip is for memory")
    spec = next((item for item in run.deck if item["id"] == body["card_id"]), None)
    if spec is None:
        raise PlayError(400, "unknown card")
    if spec["id"] in run.matched:
        raise PlayError(400, "card already matched")
    if run.open_id == spec["id"]:
        raise PlayError(400, "card already open")
    subject_type, related_type = _types(run.cfg)
    face = _face(run, spec)
    if run.open_id is None:
        run.open_id = spec["id"]
        return {
            "ok": True,
            "card_id": spec["id"],
            "face": face,
            "audio": _step_urls(
                memory_first_open_audio_steps(spec),
                subject_type,
                related_type,
            ),
            "match": None,
            "close": [],
            "page_done": False,
            "finished": False,
            "round": None,
        }
    first = next(item for item in run.deck if item["id"] == run.open_id)
    matched = memory_faces_match(first, spec)
    audio = _step_urls(
        memory_second_flip_audio(first, spec),
        subject_type,
        related_type,
    )
    run.open_id = None
    if not matched:
        return {
            "ok": False,
            "card_id": spec["id"],
            "face": face,
            "first_id": first["id"],
            "audio": audio,
            "match": False,
            "close": [first["id"], spec["id"]],
            "page_done": False,
            "finished": False,
            "round": None,
        }
    run.matched.add(first["id"])
    run.matched.add(spec["id"])
    run.placed.add(first["animal"])
    if len(run.placed) < len(run.current["animals"]):
        return {
            "ok": True,
            "card_id": spec["id"],
            "face": face,
            "first_id": first["id"],
            "audio": audio,
            "match": True,
            "close": [],
            "page_done": False,
            "finished": False,
            "round": None,
        }
    extra, done = _advance_safe(run, progress, sid)
    audio.extend(extra.pop("page_audio"))
    extra.update(
        {
            "ok": True,
            "card_id": spec["id"],
            "face": face,
            "first_id": first["id"],
            "audio": audio,
            "match": True,
            "close": [],
        }
    )
    if done:
        drop_run(sid)
    return extra
