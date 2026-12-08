"""Global paths and defaults for the vocab app."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
ROOT = Path(__file__).resolve().parent.parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", ROOT))
WEB_DIR = (RESOURCE_DIR / "web") if FROZEN else (ROOT / "web")
EXTRACTOR_DIR = (RESOURCE_DIR / "extractor") if FROZEN else (ROOT / "extractor")
FFMPEG_DIR = (RESOURCE_DIR / "ffmpeg") if FROZEN else None

APP_NAME = "回溯"

if FROZEN:
    _local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    APPDATA_ROOT = (_local / APP_NAME).resolve()
    CONFIG_PATH = APPDATA_ROOT / "app.json"
    DEFAULT_DATA_DIR = APPDATA_ROOT / "data"
    # Extractor source-video cache is intentionally independent of the
    # learning-records directory, so changing records never abandons a large
    # media cache.
    EXTRACTOR_DATA_DIR = DEFAULT_DATA_DIR / "extractor"
    DEFAULT_LIBRARY_ROOT = Path(os.environ.get(
        "VOCAB_LIBRARY_ROOT", Path.home() / "Videos" / APP_NAME))
    CEFR_PATH = RESOURCE_DIR / "vocab" / "data" / "cefr.json.gz"
else:
    APPDATA_ROOT = (ROOT / "data").resolve()
    CONFIG_PATH = APPDATA_ROOT / "app.json"
    DEFAULT_DATA_DIR = APPDATA_ROOT
    EXTRACTOR_DATA_DIR = DEFAULT_DATA_DIR / "extractor"
    DEFAULT_LIBRARY_ROOT = Path(os.environ.get(
        "VOCAB_LIBRARY_ROOT", ROOT.parent / "uttu-extractor" / "output"))
    CEFR_PATH = ROOT / "vocab" / "data" / "cefr.json.gz"


def _configured_data_dir(default: Path) -> Path:
    env = os.environ.get("VOCAB_DATA_DIR")
    if env:
        return Path(env).expanduser().resolve()
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        value = str(payload.get("data_dir") or "").strip()
        if value:
            return Path(value).expanduser().resolve()
    except (OSError, ValueError, TypeError):
        pass
    return default.resolve()


DATA_DIR = _configured_data_dir(DEFAULT_DATA_DIR)
DB_PATH = DATA_DIR / "vocab.db"
STATE_PATH = DATA_DIR / "state.json"
THUMB_DIR = DATA_DIR / "thumbs"
if FROZEN:
    DICT_DB_PATH = RESOURCE_DIR / "data" / "dict" / "ecdict.db"
    DICT_META_PATH = RESOURCE_DIR / "data" / "dict" / "meta.json"
else:
    DICT_DB_PATH = DATA_DIR / "dict" / "ecdict.db"
    DICT_META_PATH = DATA_DIR / "dict" / "meta.json"

APP_VERSION = "0.0.2"
SYNC_VERSION = 3

DEFAULT_SETTINGS = {
    "providers": ["youdao", "cefr"],
    "dict_order": ["youdao", "ecdict", "freedict", "cefr"],
    "lookup_order": ["sources", "youdao", "ecdict", "freedict", "cefr", "note"],
    "source_order": "current",
    "note_visible": True,
    "theme": "dark",
    "dict_sections": {
        "youdao": ["phonetic", "pos_groups", "forms", "etymology", "roots", "synonyms"],
        "ecdict": [],
        "freedict": [],
        "cefr": ["level", "pos_levels", "frequency"],
    },
    "preview_cefr_levels": ["B1", "B2"],
    "pronounce_accent": "us",
    "pronounce_auto": False,
    "subtitle_mode": "both",       # both | en | zh | off
    "blur_zh": False,
    "rate": 1.0,
    "library_root": "",
}
