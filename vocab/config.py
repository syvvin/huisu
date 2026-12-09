"""Global paths and defaults for the vocab app."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
ROOT = Path(__file__).resolve().parent.parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", ROOT))
WEB_DIR = (RESOURCE_DIR / "web") if FROZEN else (ROOT / "web")
EXTRACTOR_DIR = (RESOURCE_DIR / "extractor") if FROZEN else (ROOT / "extractor")
FFMPEG_DIR = (RESOURCE_DIR / "ffmpeg") if FROZEN else None

APP_NAME = "回溯"
APP_DIR = "Huisu"


def _merge_tree(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        destination = target / item.name
        if item.is_dir():
            if destination.exists():
                _merge_tree(item, destination)
            else:
                try:
                    item.rename(destination)
                except OSError:
                    shutil.copytree(item, destination, dirs_exist_ok=True)
                    shutil.rmtree(item, ignore_errors=True)
        elif not destination.exists():
            try:
                item.rename(destination)
            except OSError:
                shutil.copy2(item, destination)
                item.unlink(missing_ok=True)
    try:
        source.rmdir()
    except OSError:
        pass


def _state_word_count(folder: Path) -> int:
    try:
        payload = json.loads((folder / "state.json").read_text(encoding="utf-8"))
        words = payload.get("words")
        return len(words) if isinstance(words, list) else 0
    except (OSError, ValueError, TypeError):
        return 0


def _prefer_source_records(source: Path, target: Path) -> None:
    """If the new data folder was created empty by an early launch, replace
    its blank state/index with the authoritative legacy records."""
    if not target.exists() or not source.exists():
        return
    if _state_word_count(source) <= _state_word_count(target):
        return
    for name in ("state.json", "vocab.db"):
        destination = target / name
        if destination.exists():
            backup = destination.with_name(destination.name + ".pre-migration")
            try:
                if backup.exists():
                    backup.unlink()
                destination.replace(backup)
            except OSError:
                pass


def _move_data(source: Path, target: Path) -> None:
    if source == target or not source.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        try:
            source.rename(target)
        except OSError:
            shutil.move(str(source), str(target))
    else:
        _merge_tree(source, target)


def _migrate_frozen_appdata() -> None:
    """Move the old Chinese AppData/records location to Huisu on first launch."""
    legacy_root = (_local / APP_NAME).resolve()
    if not legacy_root.exists():
        return
    legacy_config = legacy_root / "app.json"
    payload: dict = {}
    try:
        loaded = json.loads(legacy_config.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            payload = loaded
    except (OSError, ValueError):
        payload = {}
    override = str(payload.get("data_dir") or "").strip()
    # An explicit data_dir is a user choice from an older build.  Leave that
    # path alone; only the default Chinese AppData location is migrated.
    if not override:
        try:
            source_data = legacy_root / "data"
            target_data = APPDATA_ROOT / "data"
            _prefer_source_records(source_data, target_data)
            _move_data(source_data, target_data)
        except OSError:
            pass
    if legacy_config.exists():
        try:
            if not CONFIG_PATH.exists():
                if payload.get("data_dir"):
                    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
                    CONFIG_PATH.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                else:
                    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
                    legacy_config.replace(CONFIG_PATH)
            legacy_config.unlink(missing_ok=True)
        except OSError:
            pass
    # Remove the old Chinese AppData root when only logs/empty folders remain.
    try:
        if not (legacy_root / "data").exists() and not legacy_config.exists():
            for child in list(legacy_root.iterdir()):
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
            legacy_root.rmdir()
    except OSError:
        pass


if FROZEN:
    _local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    APPDATA_ROOT = (_local / APP_DIR).resolve()
    CONFIG_PATH = APPDATA_ROOT / "app.json"
    DEFAULT_DATA_DIR = APPDATA_ROOT / "data"
    # Extractor source-video cache is intentionally independent of the
    # learning-records directory, so changing records never abandons a large
    # media cache.
    EXTRACTOR_DATA_DIR = DEFAULT_DATA_DIR / "extractor"
    DEFAULT_LIBRARY_ROOT = Path(os.environ.get(
        "VOCAB_LIBRARY_ROOT", Path.home() / "Videos" / APP_DIR))
    LEGACY_LIBRARY_ROOT = Path.home() / "Videos" / APP_NAME
    CEFR_PATH = RESOURCE_DIR / "vocab" / "data" / "cefr.json.gz"
    _migrate_frozen_appdata()
else:
    APPDATA_ROOT = (ROOT / "data").resolve()
    CONFIG_PATH = APPDATA_ROOT / "app.json"
    DEFAULT_DATA_DIR = APPDATA_ROOT
    EXTRACTOR_DATA_DIR = DEFAULT_DATA_DIR / "extractor"
    DEFAULT_LIBRARY_ROOT = Path(os.environ.get(
        "VOCAB_LIBRARY_ROOT", ROOT.parent / "uttu-extractor" / "output"))
    LEGACY_LIBRARY_ROOT = None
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
