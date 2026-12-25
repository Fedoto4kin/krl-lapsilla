"""One progress file per browser cookie. The id is the whole user."""

from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

from core.play_mode import load_mode, progress_filename
from core.profile import current_profile
from core.progress_service import ProgressService

COOKIE = "krl_sid"
MAX_AGE = 365 * 24 * 60 * 60
_SID = re.compile(r"^[0-9a-f]{32}$")


def session_root() -> Path:
    raw = os.environ.get("KRL_SESSION_DIR")
    if raw:
        root = Path(raw)
    else:
        root = Path(__file__).resolve().parents[1] / "data" / "sessions"
    root.mkdir(parents=True, exist_ok=True)
    return root


def new_sid() -> str:
    return secrets.token_hex(16)


def valid_sid(value: str | None) -> str | None:
    if value and _SID.fullmatch(value):
        return value
    return None


def resolve_sid(raw: str | None) -> tuple[str, bool]:
    """Return ``(sid, minted)``. A bad or missing cookie is replaced."""
    sid = valid_sid(raw)
    if sid is None:
        return new_sid(), True
    return sid, False


def _session_dir(sid: str) -> Path:
    folder = session_root() / sid
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def progress_for(sid: str, mode: str | None = None) -> ProgressService:
    resolved = mode if mode is not None else load_mode(mode_path(sid))
    filename = progress_filename(current_profile(), resolved)
    return ProgressService(str(_session_dir(sid) / filename))


def mode_path(sid: str) -> str:
    return str(_session_dir(sid) / "play_mode.json")
