"""Absolute paths and JSON loaders relative to the app package (not cwd)."""

import _repo  # noqa: F401

from core.paths import (  # noqa: E402
    ASSETS_DIR,
    BASE_DIR,
    CONFIGS_DIR,
    DATA_DIR,
    asset_path,
    load_config,
    load_data,
)

__all__ = [
    "ASSETS_DIR",
    "BASE_DIR",
    "CONFIGS_DIR",
    "DATA_DIR",
    "asset_path",
    "load_config",
    "load_data",
]
