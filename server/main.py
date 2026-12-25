"""One process for every visitor. Progress is a file named by the cookie."""

from __future__ import annotations

import json
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from core.paths import ASSETS_DIR
from core.play_mode import load_mode, normalize_mode, save_mode
from server.catalog import map_payload, menu_payload, theme_is_open
from server.sessions import COOKIE, MAX_AGE, mode_path, progress_for, resolve_sid
from server.drag_play import clear_runs as clear_drag
from server.drag_play import drop_piece, start_drag
from server.drag_play import drop_run as drop_drag
from server.explore_play import clear_runs as clear_explore
from server.explore_play import complete_explore, start_explore
from server.explore_play import drop_run as drop_explore
from server.finish_play import clear_runs as clear_finish
from server.finish_play import drop_finish, flip_finish, start_finish
from server.finish_play import drop_run as drop_finish_run
from server.match_play import answer_match, start_match
from server.match_play import clear_runs as clear_match
from server.match_play import drop_run as drop_match
from server.play_kit import PlayError


def drop_run(sid: str) -> None:
    drop_match(sid)
    drop_explore(sid)
    drop_drag(sid)
    drop_finish_run(sid)


def clear_all_runs() -> None:
    clear_match()
    clear_explore()
    clear_drag()
    clear_finish()

app = FastAPI()


def _secure(request: Request) -> bool:
    raw = os.environ.get("KRL_COOKIE_SECURE")
    if raw is None:
        forwarded = request.headers.get("x-forwarded-proto", "")
        proto = forwarded.split(",")[0].strip()
        return request.url.scheme == "https" or proto == "https"
    return raw.strip().lower() not in ("0", "false", "off", "no")


def _respond(
    request: Request,
    payload: dict,
    *,
    sid: str,
    minted: bool,
    status_code: int = 200,
) -> JSONResponse:
    response = JSONResponse(payload, status_code=status_code)
    if minted:
        response.set_cookie(
            COOKIE,
            sid,
            max_age=MAX_AGE,
            httponly=True,
            secure=_secure(request),
            samesite="lax",
            path="/",
        )
    return response


def _session(request: Request) -> tuple[str, bool]:
    return resolve_sid(request.cookies.get(COOKIE))


@app.get("/")
def health():
    return {"ok": True}


@app.get("/api/progress")
def get_progress(request: Request):
    sid, minted = _session(request)
    body = progress_for(sid).export()
    return _respond(request, body, sid=sid, minted=minted)


@app.put("/api/progress")
async def put_progress(request: Request):
    sid, minted = _session(request)
    try:
        document = await request.json()
        progress_for(sid).replace(document)
    except ValueError as exc:
        return _respond(
            request,
            {"error": str(exc)},
            sid=sid,
            minted=minted,
            status_code=400,
        )
    return _respond(request, progress_for(sid).export(), sid=sid, minted=minted)


@app.post("/api/progress/reset")
def reset_progress(request: Request):
    sid, minted = _session(request)
    progress_for(sid).reset_all()
    drop_run(sid)
    return _respond(request, {"maps": {}}, sid=sid, minted=minted)


async def _body(request: Request) -> dict:
    raw = await request.body()
    if not raw:
        return {}
    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise PlayError(400, "invalid json") from exc
    return document


def _mode(sid: str):
    return load_mode(mode_path(sid))


@app.get("/api/play-mode")
def get_play_mode(request: Request):
    sid, minted = _session(request)
    return _respond(request, {"mode": _mode(sid)}, sid=sid, minted=minted)


@app.put("/api/play-mode")
async def put_play_mode(request: Request):
    sid, minted = _session(request)
    try:
        document = await request.json()
    except Exception:
        return _respond(
            request,
            {"error": "invalid json"},
            sid=sid,
            minted=minted,
            status_code=400,
        )
    raw = document.get("mode") if isinstance(document, dict) else None
    mode = normalize_mode(raw)
    if mode is None:
        return _respond(
            request,
            {"error": "mode must be journey or overview"},
            sid=sid,
            minted=minted,
            status_code=400,
        )
    save_mode(mode_path(sid), mode)
    drop_run(sid)
    return _respond(request, {"mode": mode}, sid=sid, minted=minted)


@app.get("/api/menu")
def get_menu(request: Request):
    sid, minted = _session(request)
    body = menu_payload(progress_for(sid), _mode(sid))
    return _respond(request, body, sid=sid, minted=minted)


@app.get("/api/maps/{map_id}")
def get_map(request: Request, map_id: str):
    sid, minted = _session(request)
    progress = progress_for(sid)
    mode = _mode(sid)
    body = map_payload(progress, map_id, mode)
    if body is None:
        return _respond(
            request,
            {"error": "unknown map"},
            sid=sid,
            minted=minted,
            status_code=404,
        )
    if not theme_is_open(progress, map_id, mode):
        return _respond(
            request,
            {"error": "theme is closed"},
            sid=sid,
            minted=minted,
            status_code=403,
        )
    return _respond(request, body, sid=sid, minted=minted)


@app.post("/api/match/start")
async def post_match_start(request: Request):
    sid, minted = _session(request)
    try:
        body = start_match(sid, progress_for(sid), await _body(request))
    except PlayError as exc:
        return _respond(
            request,
            {"error": exc.message},
            sid=sid,
            minted=minted,
            status_code=exc.status,
        )
    return _respond(request, body, sid=sid, minted=minted)


@app.post("/api/match/answer")
async def post_match_answer(request: Request):
    sid, minted = _session(request)
    try:
        body = answer_match(sid, progress_for(sid), await _body(request))
    except PlayError as exc:
        return _respond(
            request,
            {"error": exc.message},
            sid=sid,
            minted=minted,
            status_code=exc.status,
        )
    return _respond(request, body, sid=sid, minted=minted)


async def _play(request: Request, handler):
    sid, minted = _session(request)
    try:
        body = handler(sid, progress_for(sid), await _body(request))
    except PlayError as exc:
        return _respond(
            request,
            {"error": exc.message},
            sid=sid,
            minted=minted,
            status_code=exc.status,
        )
    return _respond(request, body, sid=sid, minted=minted)


@app.post("/api/explore/start")
async def post_explore_start(request: Request):
    return await _play(request, start_explore)


@app.post("/api/explore/complete")
async def post_explore_complete(request: Request):
    return await _play(request, complete_explore)


@app.post("/api/drag/start")
async def post_drag_start(request: Request):
    return await _play(request, start_drag)


@app.post("/api/drag/drop")
async def post_drag_drop(request: Request):
    return await _play(request, drop_piece)


@app.post("/api/finish/start")
async def post_finish_start(request: Request):
    return await _play(request, start_finish)


@app.post("/api/finish/drop")
async def post_finish_drop(request: Request):
    return await _play(request, drop_finish)


@app.post("/api/finish/flip")
async def post_finish_flip(request: Request):
    return await _play(request, flip_finish)


app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")
