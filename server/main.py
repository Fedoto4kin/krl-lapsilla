"""One process for every visitor. Progress is a file named by the cookie."""

from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from server.sessions import COOKIE, MAX_AGE, progress_for, resolve_sid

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
    return _respond(request, {"maps": {}}, sid=sid, minted=minted)
