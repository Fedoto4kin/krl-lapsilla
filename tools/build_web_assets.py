"""Generate WebP web-optimized mirrors for app/assets/images/**/*.png.

Master assets stay in app/assets/images/ (1024 px RGBA PNG for kiosk/Android).
Web copies live in app/assets_web/images/ and are served transparently by nginx
when the browser sends ``Accept: image/webp`` (with PNG fallback).

Usage:
    .venv/bin/python tools/build_web_assets.py --clean
    .venv/bin/python tools/build_web_assets.py --tracked --clean
    .venv/bin/python tools/build_web_assets.py --check
"""

from __future__ import annotations

import argparse
import io
import subprocess
import sys
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = REPO_ROOT / "app" / "assets" / "images"
DST_ROOT = REPO_ROOT / "app" / "assets_web" / "images"

CARD_MAX_SIDE = 512
CARD_QUALITY = 82
BANNER_ASPECT = 3.0
BANNER_MAX_WIDTH = 1400
BANNER_QUALITY = 85
SMALL_MAX_SIDE = 320
LINEART_QUALITY = 88

# Sharp graphic assets where lossless WebP is checked alongside lossy.
LINEART_PREFIXES = ("common/map_tiles/",)
LINEART_NAMES = {
    "karielankieleh_qr.png",
    "theme_trail_paw.png",
    "theme_trail_paw_mirror.png",
}


def iter_source_pngs(src_root: Path = SRC_ROOT, *, tracked_only: bool = False) -> list[Path]:
    """Return sorted source PNG paths under src_root."""
    if tracked_only:
        res = subprocess.run(
            ["git", "ls-files", "-z", "--", str(src_root.relative_to(REPO_ROOT))],
            cwd=REPO_ROOT,
            capture_output=True,
            check=True,
        )
        paths = []
        for raw in res.stdout.split(b"\x00"):
            if not raw:
                continue
            p = REPO_ROOT / raw.decode("utf-8")
            if p.suffix.lower() == ".png" and p.is_file():
                paths.append(p)
        return sorted(paths)
    return sorted(p for p in src_root.rglob("*.png") if p.is_file())


def target_for(src: Path, src_root: Path = SRC_ROOT, dst_root: Path = DST_ROOT) -> Path:
    return (dst_root / src.relative_to(src_root)).with_suffix(".webp")


def _encode_webp(im: Image.Image, *, quality: int, lossless: bool = False) -> bytes:
    buf = io.BytesIO()
    im.save(buf, format="WEBP", quality=quality, lossless=lossless, method=5)
    return buf.getvalue()


def convert_png_to_webp_bytes(src: Path, src_root: Path = SRC_ROOT) -> bytes:
    """Convert one PNG into optimized WebP bytes without upscaling."""
    rel = src.relative_to(src_root).as_posix()
    is_lineart = rel.startswith(LINEART_PREFIXES) or src.name in LINEART_NAMES

    with Image.open(src) as opened:
        im = opened.convert("RGBA") if "A" in opened.getbands() else opened.convert("RGB")
        w, h = im.size
        long_side = max(w, h)

        if is_lineart:
            lossy = _encode_webp(im, quality=LINEART_QUALITY, lossless=False)
            lossless = _encode_webp(im, quality=100, lossless=True)
            return lossless if len(lossless) <= len(lossy) else lossy

        if h > 0 and (w / h) > BANNER_ASPECT:
            if w > BANNER_MAX_WIDTH:
                new_h = max(1, round(h * (BANNER_MAX_WIDTH / w)))
                im = im.resize((BANNER_MAX_WIDTH, new_h), Image.Resampling.LANCZOS)
            return _encode_webp(im, quality=BANNER_QUALITY)

        if long_side > CARD_MAX_SIDE:
            im.thumbnail((CARD_MAX_SIDE, CARD_MAX_SIDE), Image.Resampling.LANCZOS)
        elif long_side <= SMALL_MAX_SIDE:
            return _encode_webp(im, quality=LINEART_QUALITY)

        return _encode_webp(im, quality=CARD_QUALITY)


def sync_web_assets(
    *,
    tracked_only: bool = False,
    clean: bool = False,
    force: bool = False,
) -> tuple[int, int, int, int]:
    """Build missing/outdated WebP mirrors. Returns (built, skipped, removed, total_bytes)."""
    sources = iter_source_pngs(tracked_only=tracked_only)
    expected: set[Path] = set()
    built = 0
    skipped = 0

    for src in sources:
        dst = target_for(src)
        expected.add(dst)
        if not force and dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
            skipped += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(convert_png_to_webp_bytes(src))
        built += 1

    removed = 0
    if clean and DST_ROOT.exists():
        for existing in sorted(DST_ROOT.rglob("*.webp")):
            if existing not in expected:
                existing.unlink()
                removed += 1
        for folder in sorted(DST_ROOT.rglob("*"), reverse=True):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()

    total_bytes = sum(p.stat().st_size for p in expected if p.is_file())
    return built, skipped, removed, total_bytes


def check_web_assets(*, tracked_only: bool = True) -> tuple[list[Path], list[Path]]:
    """Return (missing_webp_targets, orphan_webp_files)."""
    sources = iter_source_pngs(tracked_only=tracked_only)
    expected = {target_for(src) for src in sources}
    missing = sorted(p for p in expected if not p.is_file())
    existing = set(DST_ROOT.rglob("*.webp")) if DST_ROOT.exists() else set()
    orphans = sorted(existing - expected)
    return missing, orphans


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tracked",
        action="store_true",
        help="Process only git-tracked PNGs under app/assets/images/.",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Delete orphaned .webp files that no longer have a source .png.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate every .webp even when newer than source .png.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify parity without writing files (exits 1 on mismatch).",
    )
    args = parser.parse_args(argv)

    if args.check:
        missing, orphans = check_web_assets(tracked_only=True)
        for p in missing:
            print(f"MISSING: {p.relative_to(REPO_ROOT)}", file=sys.stderr)
        for p in orphans:
            print(f"ORPHAN:  {p.relative_to(REPO_ROOT)}", file=sys.stderr)
        if missing or orphans:
            return 1
        print("OK: app/assets_web/images matches tracked PNGs.")
        return 0

    built, skipped, removed, total_bytes = sync_web_assets(
        tracked_only=args.tracked,
        clean=args.clean,
        force=args.force,
    )
    orig_bytes = sum(p.stat().st_size for p in iter_source_pngs(tracked_only=args.tracked))
    print(
        f"Web assets synced: built={built}, skipped={skipped}, removed={removed}; "
        f"{orig_bytes / 1024 / 1024:.2f} MB PNG -> {total_bytes / 1024 / 1024:.2f} MB WebP "
        f"({orig_bytes / max(total_bytes, 1):.1f}x smaller)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
