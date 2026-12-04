import json
import os
from pathlib import Path
from typing import Any

from nonebot_plugin_localstore import get_plugin_data_file


def _state_path() -> Path:
    return get_plugin_data_file("state.json")


def default_state() -> dict[str, Any]:
    return {
        "subscription": None,
        "initialized": False,
        "last_poll_at": None,
        "last_error": None,
        "assignments": {},
        "announcements": {},
        "files": {},
    }


def load_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return default_state()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default_state()
    state = default_state()
    state.update(data)
    return state


def save_state(state: dict[str, Any]) -> None:
    path = _state_path()
    tmp = path.parent / f"{path.name}.tmp"
    tmp.write_text(
        json.dumps(
            state,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )
    os.replace(tmp, path)