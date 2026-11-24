#!/usr/bin/env python3
"""Copy entity/phrase speech clips from MHKK miun-harpaukset into app/assets/audio.

Usage (from repo root):
  python3 tools/import_audio_from_mhkk.py

Does not invent clips: exact word_clean match only. Missing ids are reported.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "app"
DATA = APP / "assets" / "data"
AUDIO_OUT = APP / "assets" / "audio"

DEFAULT_MHKK = Path(
    "/home/tolli/Projects/KRL/karielankieleh/miun-harpaukset"
)

# entity_type → audio folder under assets/audio/
TYPE_FOLDER = {
    "animal": "animals",
    "food": "food",
    "home": "home",
    "baby": "baby",
}

# Local phrase id → MHKK word_clean
PHRASES = {
    # correct-answer pool (random in match)
    "hyvin": "hyvin",  # proxy for TZ «Hyviin!»
    "ka": "ka",
    "da": "da",
    "verno": "verno",
    "oigie": "oigie",
    "toži": "toži",  # правда / истина
    # wrong-answer pool
    "ei": "ei",
    "valehuš": "valehuš",
    "hairahuš": "hairahuš",  # ошибка / промах
    # unused in UI feedback
    "molocca": "moločča",  # «молодец» — in the correct pool, never for mistakes
}


def load_entities():
    """Return list of (entity_id, krl, folder)."""
    items = []
    for path, etype in (
        (DATA / "entities_animals.json", "animal"),
        (DATA / "entities_food.json", "food"),
        (DATA / "entities_home.json", "home"),
        (DATA / "entities_baby.json", "baby"),
    ):
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        folder = TYPE_FOLDER[etype]
        for eid, meta in data.items():
            items.append((eid, meta["krl"], folder))
    return items


def index_lexicon(fixture_path: Path):
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    speeches = {}
    by_clean = {}
    for row in data:
        model = row.get("model", "")
        pk = row.get("pk")
        fields = row.get("fields") or {}
        if model.endswith("speech"):
            speeches[pk] = fields
        elif model.endswith("word") or model == "lexicon.word":
            clean = (fields.get("word_clean") or "").strip()
            if clean:
                by_clean.setdefault(clean, []).append(
                    (pk, fields.get("word"), fields.get("speech"))
                )
    return by_clean, speeches


def resolve_mp3(by_clean, speeches, media_root: Path, word_clean: str):
    for _pk, _word, speech_id in by_clean.get(word_clean, []):
        if not speech_id:
            continue
        sp = speeches.get(speech_id)
        if not sp or not sp.get("mp3"):
            continue
        src = media_root / sp["mp3"]
        if src.is_file():
            return src
    return None


def copy_one(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def convert_to_ogg(src: Path, dest_ogg: Path) -> bool:
    """MHKK mp3 often won't play via Pulse/SDL2; re-encode to ogg."""
    dest_ogg.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(src),
                "-c:a", "libvorbis", "-q:a", "5",
                str(dest_ogg),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return dest_ogg.is_file()
    except (OSError, subprocess.CalledProcessError):
        return False


def main(argv=None):
    argv = argv or sys.argv[1:]
    mhkk = Path(argv[0]) if argv else DEFAULT_MHKK
    fixture = mhkk / "app" / "lexicon" / "fixtures" / "lexicon.json"
    media = mhkk / "app" / "media"

    if not fixture.is_file():
        print(f"ERROR: fixture not found: {fixture}", file=sys.stderr)
        return 1
    if not media.is_dir():
        print(f"ERROR: media not found: {media}", file=sys.stderr)
        return 1

    print(f"MHKK: {mhkk}")
    print(f"Loading lexicon fixture ({fixture.stat().st_size // 1024} KiB)…")
    by_clean, speeches = index_lexicon(fixture)

    ok = missing = 0
    print("\n=== entities ===")
    for eid, krl, folder in load_entities():
        dest = AUDIO_OUT / folder / f"{eid}.ogg"
        src = resolve_mp3(by_clean, speeches, media, krl)
        if src is None:
            print(f"MISSING  {folder}/{eid}.ogg  (krl={krl!r})")
            missing += 1
            continue
        if not convert_to_ogg(src, dest):
            print(f"FAIL     {folder}/{eid}.ogg  (ffmpeg) ← {src.name}")
            missing += 1
            continue
        # drop stale mp3 if present
        stale = dest.with_suffix(".mp3")
        if stale.is_file():
            stale.unlink()
        print(f"OK       {folder}/{eid}.ogg  ← {src.name}")
        ok += 1

    print("\n=== phrases ===")
    for phrase_id, word_clean in PHRASES.items():
        dest = AUDIO_OUT / "phrases" / f"{phrase_id}.ogg"
        src = resolve_mp3(by_clean, speeches, media, word_clean)
        if src is None:
            print(f"MISSING  phrases/{phrase_id}.ogg  (word_clean={word_clean!r})")
            missing += 1
            continue
        if not convert_to_ogg(src, dest):
            print(f"FAIL     phrases/{phrase_id}.ogg  (ffmpeg)")
            missing += 1
            continue
        stale = dest.with_suffix(".mp3")
        if stale.is_file():
            stale.unlink()
        print(f"OK       phrases/{phrase_id}.ogg  ← {src.name}")
        ok += 1

    print(f"\nDone: {ok} copied+converted, {missing} missing → {AUDIO_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
