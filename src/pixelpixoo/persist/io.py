"""Config path helpers and atomic YAML I/O."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


def config_path() -> Path:
    return Path(os.environ.get("PIXELPIXOO_CONFIG", "config.yaml"))


def raw_yaml(path: Path | None = None) -> dict[str, Any]:
    target = path or config_path()
    if not target.is_file():
        return {}
    data = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError("Config root must be a mapping")
    return data


def save_yaml(data: dict[str, Any], path: Path | None = None) -> None:
    """Atomically write YAML (temp file + replace)."""
    target = path or config_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    dumped = yaml.safe_dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(dumped, encoding="utf-8")
    tmp.replace(target)
