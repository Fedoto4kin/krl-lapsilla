"""Per-theme progress on the main menu.

Each theme keeps its own trail. Game builds mark a theme done when every
catalog node is finished; that is also when the map pulses Back.
Journey on web/android opens the next theme only after the previous trail
is done. Overview and kiosk leave every theme open.
"""

from __future__ import annotations

from typing import Callable

from core.progress_service import STATUS_DONE


def theme_rows(items: list, load_map: Callable[[str], dict]) -> list[dict]:
    """Menu items that open a map, in carousel order."""
    rows = []
    for item in items:
        if item.get("action") != "menu" or not item.get("config"):
            continue
        cfg = load_map(item["config"]) or {}
        node_ids = [
            btn["id"]
            for btn in (cfg.get("buttons") or [])
            if btn.get("id") and btn.get("enabled", True)
        ]
        rows.append(
            {
                "config": item["config"],
                "map_id": cfg.get("id"),
                "node_ids": node_ids,
            }
        )
    return rows


def theme_done(progress, map_id: str | None, node_ids: list[str]) -> bool:
    if not progress or not map_id or not node_ids:
        return False
    return all(progress.status(map_id, nid) == STATUS_DONE for nid in node_ids)
