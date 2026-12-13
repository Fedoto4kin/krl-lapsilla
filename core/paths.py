"""Absolute paths and JSON loaders relative to the app package (not cwd)."""

import json
import os

# core/ lives next to app/; assets and configs stay in the Kivy package.
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(_REPO, "app")
BASE_DIR = APP_DIR
DATA_DIR = os.path.join(BASE_DIR, "assets", "data")
CONFIGS_DIR = os.path.join(BASE_DIR, "configs")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def asset_path(rel) -> str:
    """Resolve asset path relative to app BASE_DIR. Absolute paths pass through."""
    if not rel:
        return rel
    if os.path.isabs(rel):
        return rel
    return os.path.join(BASE_DIR, rel)


def load_data(filename: str) -> dict:
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_config(rel_path: str) -> dict:
    path = os.path.join(CONFIGS_DIR, rel_path)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
