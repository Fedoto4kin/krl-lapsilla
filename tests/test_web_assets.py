"""Checks that app/assets_web/images/**/*.webp stays in sync with app/assets/images/**/*.png."""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = REPO_ROOT / "app" / "assets" / "images"
DST_ROOT = REPO_ROOT / "app" / "assets_web" / "images"

CARD_DIRS = {"animals", "food", "home", "baby"}
MAX_CARD_WEBP_BYTES = 120 * 1024


def _tracked_pngs() -> list[Path]:
    if (REPO_ROOT / ".git").exists():
        res = subprocess.run(
            ["git", "ls-files", "-z", "--", "app/assets/images"],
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
    return sorted(p for p in SRC_ROOT.rglob("*.png") if p.is_file())


class TestWebAssets(unittest.TestCase):
    def test_webp_mirrors_match_tracked_pngs(self) -> None:
        sources = _tracked_pngs()
        self.assertGreater(len(sources), 0, "Expected tracked PNG assets under app/assets/images")

        expected = {(DST_ROOT / src.relative_to(SRC_ROOT)).with_suffix(".webp") for src in sources}
        existing = set(DST_ROOT.rglob("*.webp")) if DST_ROOT.exists() else set()

        missing = sorted(p.relative_to(REPO_ROOT).as_posix() for p in expected - existing)
        orphans = sorted(p.relative_to(REPO_ROOT).as_posix() for p in existing - expected)

        self.assertEqual(
            missing,
            [],
            "Missing WebP mirrors; run `.venv/bin/python tools/build_web_assets.py --tracked --clean`",
        )
        self.assertEqual(
            orphans,
            [],
            "Orphaned WebP files; run `.venv/bin/python tools/build_web_assets.py --tracked --clean`",
        )

    def test_webp_files_valid_and_compact(self) -> None:
        for src in _tracked_pngs():
            rel = src.relative_to(SRC_ROOT)
            dst = (DST_ROOT / rel).with_suffix(".webp")
            self.assertTrue(dst.is_file(), f"Missing {dst}")
            size = dst.stat().st_size
            self.assertGreater(size, 0, f"Empty WebP file: {dst}")

            with Image.open(dst) as im:
                self.assertEqual(im.format, "WEBP", f"Not a WebP file: {dst}")

            if rel.parts and rel.parts[0] in CARD_DIRS:
                self.assertLessEqual(
                    size,
                    MAX_CARD_WEBP_BYTES,
                    f"WebP card too large ({size} bytes): {dst.relative_to(REPO_ROOT)}",
                )


if __name__ == "__main__":
    unittest.main()
