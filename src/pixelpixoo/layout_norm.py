"""Shared display / views / row_pattern normalization for config load and persist."""

from __future__ import annotations

from typing import Any


def parse_row_pattern(raw: object) -> list[int]:
    """Accept a list or comma/dash-separated string of 1 (full) / 2 (split) cells."""
    if raw is None:
        return []
    values: list[object]
    if isinstance(raw, str):
        values = [p.strip() for p in raw.replace("-", ",").split(",") if p.strip()]
    elif isinstance(raw, list):
        values = list(raw)
    else:
        return []
    out: list[int] = []
    for value in values:
        try:
            n = int(value)
        except (TypeError, ValueError):
            continue
        if n in (1, 2):
            out.append(n)
    return out


def normalize_display(display: Any, *, default_layout: str = "focus") -> dict[str, Any]:
    d = display if isinstance(display, dict) else {}
    tiles = [str(t).strip() for t in (d.get("tiles") or []) if str(t).strip()]
    return {
        "text_scale": str(d.get("text_scale") or "normal"),
        "layout": str(d.get("layout") or default_layout),
        "show_header": bool(d.get("show_header", True)),
        "show_borders": bool(d.get("show_borders", True)),
        "tiles": tiles,
        "row_pattern": parse_row_pattern(d.get("row_pattern")),
    }


def normalize_views(views: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in views or []:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        out.append(
            {
                "name": str(item["name"])[:10],
                "layout": str(item.get("layout", "list")),
                "text_scale": str(item.get("text_scale", "compact")),
                "show_header": bool(item.get("show_header", True)),
                "show_borders": bool(item.get("show_borders", True)),
                "tiles": [
                    str(t).strip() for t in (item.get("tiles") or []) if str(t).strip()
                ],
                "row_pattern": parse_row_pattern(item.get("row_pattern")),
            }
        )
    return out


def feature_block_enabled(
    raw_block: dict[str, Any] | None,
    *,
    loaded_present: bool,
    default_when_missing: bool = False,
) -> bool:
    """UI-facing enabled flag: explicit false wins; else loaded or raw default."""
    if isinstance(raw_block, dict) and raw_block.get("enabled") is False:
        return False
    if loaded_present:
        return True
    if isinstance(raw_block, dict):
        return bool(raw_block.get("enabled", default_when_missing))
    return default_when_missing
