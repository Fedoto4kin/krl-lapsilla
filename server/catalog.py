"""Menu and map documents for the web shell. Rules stay in core."""

from __future__ import annotations

from core.paths import load_config, load_data
from core.play_mode import theme_open, unlock_free
from core.profile import current_profile
from core.progress_service import STATUS_DONE
from core.theme_trail import theme_done, theme_rows

WEB_ACTIONS = frozenset({"explore", "match", "drag_feed", "pair_review"})


def image_url(rel: str) -> str:
    """Browser path. Menu icons are under images/; entity files already include assets/."""
    rel = (rel or "").lstrip("/")
    if rel.startswith("assets/"):
        return "/" + rel
    return "/assets/images/" + rel


def _menu():
    return load_config("menus/main_menu.json")


def _maps():
    """map_id → (config path, document)."""
    found = {}
    for item in _menu().get("items") or []:
        rel = item.get("config")
        if not rel:
            continue
        cfg = load_config(rel)
        map_id = cfg.get("id")
        if map_id:
            found[map_id] = (rel, cfg)
    return found


def map_button(map_id: str, node_id: str) -> dict | None:
    found = _maps().get(map_id)
    if found is None:
        return None
    _rel, cfg = found
    for btn in cfg.get("buttons") or []:
        if btn.get("id") == node_id:
            return btn
    return None


def _theme_rows() -> list:
    return theme_rows(_menu().get("items") or [], load_config)


def theme_is_open(progress, map_id: str, mode: str | None) -> bool:
    return theme_open(progress, mode, map_id, _theme_rows(), current_profile())


def menu_payload(progress, mode: str | None = None) -> dict:
    menu = _menu()
    rows = {row["config"]: row for row in _theme_rows()}
    profile = current_profile()
    ordered = list(rows.values())
    themes = []
    for item in menu.get("items") or []:
        row = rows.get(item.get("config"))
        if row is None:
            continue
        opened = theme_open(progress, mode, row["map_id"], ordered, profile)
        node_ids = row["node_ids"]
        done_count = 0
        if progress and row["map_id"]:
            done_count = sum(
                1
                for node_id in node_ids
                if progress.status(row["map_id"], node_id) == STATUS_DONE
            )
        themes.append(
            {
                "title": item.get("title") or "",
                "subtitle": item.get("subtitle") or "",
                "ink": item.get("ink"),
                "icon_big": image_url(item.get("icon_big") or ""),
                "icon_small": image_url(item.get("icon_small") or ""),
                "map_id": row["map_id"],
                "done": theme_done(progress, row["map_id"], node_ids),
                "done_count": done_count,
                "node_count": len(node_ids),
                "locked": not opened,
            }
        )
    return {"themes": themes, "mode": mode}


def _tile_catalog() -> dict:
    data = load_data("map_tiles.json")
    return {tile["id"]: tile for tile in data.get("tiles") or [] if tile.get("id")}


def map_payload(progress, map_id: str, mode: str | None = None) -> dict | None:
    found = _maps().get(map_id)
    if found is None:
        return None
    _rel, cfg = found
    layout = cfg.get("layout") or {}
    positions = layout.get("positions") or []
    buttons = [btn for btn in (cfg.get("buttons") or []) if btn.get("id")]
    enabled_ids = [btn["id"] for btn in buttons if btn.get("enabled", True)]
    opened = theme_is_open(progress, map_id, mode)
    free = unlock_free(current_profile(), mode)
    invite = progress.next_invite(map_id, enabled_ids, enabled_ids=enabled_ids)
    catalog = _tile_catalog()
    tiles = []
    for entry in cfg.get("background_tiles") or []:
        if not isinstance(entry, dict):
            continue
        meta = catalog.get(entry.get("id"))
        if meta is None:
            continue
        tiles.append(
            {
                "id": entry["id"],
                "image": image_url(meta.get("image") or ""),
                "x": entry.get("x"),
                "y": entry.get("y"),
                "w": entry.get("w"),
                "h": entry.get("h"),
            }
        )
    nodes = []
    for index, btn in enumerate(buttons):
        node_id = btn["id"]
        enabled = btn.get("enabled", True)
        playable = opened and progress.is_node_playable(
            map_id,
            node_id,
            enabled_ids,
            catalog_enabled=enabled,
            unlock_free=free,
            enabled_ids=enabled_ids,
        )
        done = progress.status(map_id, node_id) == STATUS_DONE
        xy = positions[index] if index < len(positions) else [0.5, 0.15 * (index + 1)]
        nodes.append(
            {
                "id": node_id,
                "text": btn.get("text") or "",
                "subtext": btn.get("subtext") or "",
                "icon": image_url(btn["icon"]) if btn.get("icon") else "",
                "color": btn.get("color"),
                "action": btn.get("action") or "",
                "config": btn.get("config") or "",
                "x": xy[0],
                "y": xy[1],
                "playable": playable,
                "done": done,
                "invite": bool(playable and node_id == invite),
                "launch": bool(
                    playable and btn.get("action") in WEB_ACTIONS
                ),
            }
        )
    return {
        "id": map_id,
        "title": cfg.get("title") or "",
        "trail_color": layout.get("trail_color"),
        "map_height_factor": layout.get("map_height_factor", 1.9),
        "theme_done": theme_done(progress, map_id, enabled_ids),
        "tiles": tiles,
        "nodes": nodes,
    }
