"""Persistent map-node progress (not started / in progress / done)."""

from __future__ import annotations

import json
import os
from typing import Iterable


STATUS_NOT_STARTED = "not_started"
STATUS_IN_PROGRESS = "in_progress"
STATUS_DONE = "done"

VALID_STATUSES = frozenset(
    {STATUS_NOT_STARTED, STATUS_IN_PROGRESS, STATUS_DONE}
)

# Soft watercolor washes for map nodes (ТЗ §3.2).
STATUS_COLORS = {
    STATUS_NOT_STARTED: [0.62, 0.62, 0.64, 1],
    STATUS_IN_PROGRESS: [0.90, 0.72, 0.22, 1],
    STATUS_DONE: [0.28, 0.62, 0.38, 1],
}


def display_color(status: str) -> list:
    """Wash colour for a map node by progress status."""
    if status not in STATUS_COLORS:
        status = STATUS_NOT_STARTED
    return list(STATUS_COLORS[status])


class ProgressService:
    """JSON file store: maps[map_id][node_id] -> status string."""

    def __init__(self, path: str):
        self.path = path
        self._data = {"maps": {}}
        self._load()

    def _load(self):
        if not os.path.isfile(self.path):
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, json.JSONDecodeError):
            return
        if isinstance(raw, dict) and isinstance(raw.get("maps"), dict):
            self._data = {"maps": raw["maps"]}

    def _save(self):
        directory = os.path.dirname(self.path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, self.path)

    def status(self, map_id: str, node_id: str) -> str:
        maps = self._data["maps"]
        node = (maps.get(map_id) or {}).get(node_id)
        if node in VALID_STATUSES:
            return node
        return STATUS_NOT_STARTED

    def color_for(self, map_id: str, node_id: str) -> list:
        return display_color(self.status(map_id, node_id))

    def mark_started(self, map_id: str, node_id: str) -> str:
        """Set in_progress unless already done. Returns resulting status."""
        current = self.status(map_id, node_id)
        if current == STATUS_DONE:
            return current
        return self._set(map_id, node_id, STATUS_IN_PROGRESS)

    def mark_done(self, map_id: str, node_id: str) -> str:
        return self._set(map_id, node_id, STATUS_DONE)

    def reset_all(self) -> None:
        """Clear progress for every map and persist."""
        self._data = {"maps": {}}
        self._save()

    def reset_map(self, map_id: str) -> None:
        """Clear progress for one map theme and persist."""
        maps = self._data["maps"]
        if map_id in maps:
            del maps[map_id]
            self._save()

    def snapshot_map(self, map_id: str) -> dict:
        """Copy of one map's node→status (empty if the map has no entries)."""
        nodes = self._data["maps"].get(map_id)
        if not isinstance(nodes, dict):
            return {}
        return {
            nid: status
            for nid, status in nodes.items()
            if status in VALID_STATUSES
        }

    def restore_map(self, map_id: str, snapshot: dict | None) -> None:
        """Replace one map's progress from a snapshot (None/{} clears it)."""
        maps = self._data["maps"]
        if not snapshot:
            if map_id in maps:
                del maps[map_id]
                self._save()
            return
        cleaned = {
            str(nid): status
            for nid, status in snapshot.items()
            if status in VALID_STATUSES
        }
        if not cleaned:
            if map_id in maps:
                del maps[map_id]
                self._save()
            return
        maps[map_id] = cleaned
        self._save()

    def _set(self, map_id: str, node_id: str, status: str) -> str:
        if status not in VALID_STATUSES:
            raise ValueError(f"Unknown progress status: {status!r}")
        maps = self._data["maps"]
        if map_id not in maps or not isinstance(maps[map_id], dict):
            maps[map_id] = {}
        maps[map_id][node_id] = status
        self._save()
        return status

    def next_invite(
        self,
        map_id: str,
        node_ids: Iterable[str],
        *,
        enabled_ids: Iterable[str] | None = None,
    ) -> str | None:
        """First node in trail order that is enabled and not yet done."""
        enabled = set(enabled_ids) if enabled_ids is not None else None
        for node_id in node_ids:
            if enabled is not None and node_id not in enabled:
                continue
            if self.status(map_id, node_id) != STATUS_DONE:
                return node_id
        return None

    def is_node_playable(
        self,
        map_id: str,
        node_id: str,
        node_ids: Iterable[str],
        *,
        catalog_enabled: bool = True,
        unlock_free: bool = True,
        enabled_ids: Iterable[str] | None = None,
    ) -> bool:
        """Whether the player may open this map node.

        Free (kiosk): any catalog-enabled node.
        Sequential (web/android): done nodes stay open; only the invite
        (first not-done among catalog-enabled) is newly available.
        """
        if not catalog_enabled or not node_id:
            return False
        if unlock_free:
            return True
        if self.status(map_id, node_id) == STATUS_DONE:
            return True
        invite = self.next_invite(map_id, node_ids, enabled_ids=enabled_ids)
        return node_id == invite

    def export(self) -> dict:
        """Copy of the saved document: ``{"maps": {map_id: {node_id: status}}}``."""
        maps = {}
        for map_id in self._data["maps"]:
            snap = self.snapshot_map(map_id)
            if snap:
                maps[map_id] = snap
        return {"maps": maps}

    def replace(self, document: dict) -> None:
        """Replace every map from a document. Unknown statuses are rejected."""
        if not isinstance(document, dict):
            raise ValueError("progress document must be an object")
        raw_maps = document.get("maps", {})
        if not isinstance(raw_maps, dict):
            raise ValueError("progress document needs a maps object")
        cleaned: dict = {}
        for map_id, nodes in raw_maps.items():
            if not isinstance(nodes, dict):
                raise ValueError(f"map {map_id!r} must be an object")
            cleaned_nodes = {}
            for node_id, status in nodes.items():
                if status not in VALID_STATUSES:
                    raise ValueError(f"Unknown progress status: {status!r}")
                cleaned_nodes[str(node_id)] = status
            if cleaned_nodes:
                cleaned[str(map_id)] = cleaned_nodes
        self._data = {"maps": cleaned}
        self._save()

    def completed_fraction(
        self, map_id: str, node_ids: Iterable[str]
    ) -> float:
        ids = list(node_ids)
        if not ids:
            return 0.0
        done = sum(
            1 for nid in ids if self.status(map_id, nid) == STATUS_DONE
        )
        return done / len(ids)
