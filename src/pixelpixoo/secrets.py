"""Process env + on-disk `.env` secret helpers (no config-load dependency)."""

from __future__ import annotations

import os
from pathlib import Path

SECRET_KEYS = ("PIXOO_IP", "GOOGLE_MAPS_API_KEY", "SENSIBO_API_KEY", "PIXELPIXOO_PREVIEW")


def env_path() -> Path:
    return Path(os.environ.get("PIXELPIXOO_ENV", ".env"))


def secret_value(name: str) -> str:
    """Resolve a secret from the process env, falling back to .env on disk."""
    return os.environ.get(name, "") or read_env_file().get(name, "")


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 4:
        return "••••"
    return f"••••{value[-4:]}"


def read_env_file(path: Path | None = None) -> dict[str, str]:
    target = path or env_path()
    values: dict[str, str] = {}
    if not target.is_file():
        return values
    for line in target.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, raw = stripped.partition("=")
        values[key.strip()] = raw.strip().strip('"').strip("'")
    return values


def write_env_updates(updates: dict[str, str | None], path: Path | None = None) -> None:
    """Update keys in .env. None means leave unchanged; '' clears the value."""
    target = path or env_path()
    existing_lines: list[str] = []
    if target.is_file():
        existing_lines = target.read_text(encoding="utf-8").splitlines()

    keys_done: set[str] = set()
    new_lines: list[str] = []
    for line in existing_lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in updates:
                val = updates[key]
                keys_done.add(key)
                if val is None:
                    new_lines.append(line)
                else:
                    new_lines.append(f"{key}={val}")
                continue
        new_lines.append(line)

    for key, val in updates.items():
        if key in keys_done or val is None:
            continue
        new_lines.append(f"{key}={val}")

    target.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(new_lines).rstrip() + "\n"
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(target)

    # Keep process env in sync for immediate reload
    for key, val in updates.items():
        if val is None:
            continue
        if val == "":
            os.environ.pop(key, None)
        else:
            os.environ[key] = val
