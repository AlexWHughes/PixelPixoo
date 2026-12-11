"""UI-safe public config view and tile options."""

from __future__ import annotations

import os
from typing import Any

from pixelpixoo.config import (
    F1_SESSION_IDS,
    LABEL_MAX,
    AppConfig,
    load_config,
)
from pixelpixoo.layout_norm import feature_block_enabled
from pixelpixoo.renderer import parse_hex_color
from pixelpixoo.schedule import DEFAULT_TZ, WEEKDAY_YAML, schedule_public_dict
from pixelpixoo.screens.bins import LABEL_MAX as BIN_LABEL_MAX
from pixelpixoo.secrets import mask_secret, read_env_file, secret_value

from .io import raw_yaml


def public_config_dict(cfg: AppConfig | None = None) -> dict[str, Any]:
    """UI-safe config view (secrets masked, never raw)."""
    env = read_env_file()
    google = secret_value("GOOGLE_MAPS_API_KEY")
    sensibo = secret_value("SENSIBO_API_KEY")
    preview = os.environ.get("PIXELPIXOO_PREVIEW") or env.get("PIXELPIXOO_PREVIEW", "")

    loaded = cfg or load_config()
    raw = raw_yaml()

    weather_raw = raw.get("weather") if isinstance(raw.get("weather"), dict) else {}
    traffic_raw = raw.get("traffic") if isinstance(raw.get("traffic"), dict) else {}
    sensibo_raw = raw.get("sensibo") if isinstance(raw.get("sensibo"), dict) else {}

    weather_enabled = feature_block_enabled(
        weather_raw if weather_raw else None,
        loaded_present=bool(loaded.weather),
    )

    traffic_routes = []
    if loaded.traffic:
        traffic_routes = [
            {"name": r.name, "origin": r.origin, "destination": r.destination}
            for r in loaded.traffic.routes
        ]
    elif traffic_raw.get("routes"):
        traffic_routes = [
            {
                "name": str(r.get("name", ""))[:8],
                "origin": str(r.get("origin", "")),
                "destination": str(r.get("destination", "")),
            }
            for r in traffic_raw.get("routes", [])
            if isinstance(r, dict)
        ]

    sensibo_devices = []
    if loaded.sensibo:
        sensibo_devices = [
            {"label": d.label, "pod_id": d.pod_id, "room": d.room}
            for d in loaded.sensibo.devices
        ]
    elif sensibo_raw.get("devices"):
        sensibo_devices = [
            {
                "label": str(d.get("label", ""))[:LABEL_MAX],
                "pod_id": str(d.get("pod_id", "")),
                "room": str(d.get("room", "")),
            }
            for d in sensibo_raw.get("devices", [])
            if isinstance(d, dict)
        ]

    sb = loaded.sensibo

    w = loaded.weather
    weather_block = {
        "enabled": weather_enabled,
        "latitude": w.latitude if w else weather_raw.get("latitude", -33.8688),
        "longitude": w.longitude if w else weather_raw.get("longitude", 151.2093),
        "label": w.label if w else weather_raw.get("label", "HOME"),
        "timezone": w.timezone if w else weather_raw.get("timezone", DEFAULT_TZ),
        "forecast_days": (
            w.forecast_days if w else int(weather_raw.get("forecast_days", 1))
        ),
        "show_current": (
            w.show_current if w else bool(weather_raw.get("show_current", True))
        ),
        "show_forecast": (
            w.show_forecast if w else bool(weather_raw.get("show_forecast", False))
        ),
    }

    return {
        "pixoo_ip": loaded.pixoo_ip,
        "rotate_seconds": loaded.rotate_seconds,
        "brightness": loaded.brightness,
        "preview_mode": bool(preview),
        "preview_dir": preview or "/preview",
        "enable_f1": loaded.f1.enabled,
        "enable_countdown": loaded.enable_countdown,
        "f1": {
            "enabled": loaded.f1.enabled,
            "sessions": list(loaded.f1.sessions),
            "mode": loaded.f1.mode,
            "show_countdown": loaded.f1.show_countdown,
            "show_datetime": loaded.f1.show_datetime,
            "show_race_name": loaded.f1.show_race_name,
            "show_country": loaded.f1.show_country,
            "session_options": list(F1_SESSION_IDS),
        },
        "weather": weather_block,
        "traffic": {
            "enabled": feature_block_enabled(
                traffic_raw if traffic_raw else None,
                loaded_present=bool(loaded.traffic),
            ),
            "routes": traffic_routes,
        },
        "google_maps_api_key_set": bool(google),
        "google_maps_api_key_hint": mask_secret(google),
        "sensibo": {
            "enabled": feature_block_enabled(
                sensibo_raw if isinstance(sensibo_raw, dict) else None,
                loaded_present=bool(loaded.sensibo),
            ),
            "devices": sensibo_devices,
            "auto_discover": len(sensibo_devices) == 0,
            "show_temp": sb.show_temp if sb else bool(sensibo_raw.get("show_temp", True)),
            "show_humidity": (
                sb.show_humidity if sb else bool(sensibo_raw.get("show_humidity", True))
            ),
            "show_power": sb.show_power if sb else bool(sensibo_raw.get("show_power", True)),
            "show_mode": sb.show_mode if sb else bool(sensibo_raw.get("show_mode", True)),
            "show_target": (
                sb.show_target if sb else bool(sensibo_raw.get("show_target", True))
            ),
            "show_room": sb.show_room if sb else bool(sensibo_raw.get("show_room", True)),
        },
        "sensibo_api_key_set": bool(sensibo),
        "sensibo_api_key_hint": mask_secret(sensibo),
        "countdown": [{"label": c.label, "at": c.at} for c in loaded.countdown],
        "bins": _bins_public(loaded, raw),
        "display": {
            "text_scale": loaded.display.text_scale,
            "layout": loaded.display.layout,
            "show_header": loaded.display.show_header,
            "show_borders": loaded.display.show_borders,
            "tiles": list(loaded.display.tiles),
            "row_pattern": list(loaded.display.row_pattern),
        },
        "tile_options": _tile_options(loaded, sensibo_devices, traffic_routes),
        "views": [
            {
                "name": v.name,
                "layout": v.layout,
                "text_scale": v.text_scale,
                "show_header": v.show_header,
                "show_borders": v.show_borders,
                "tiles": list(v.tiles),
                "row_pattern": list(v.row_pattern),
            }
            for v in loaded.views
        ],
        "schedule": schedule_public_dict(loaded.schedule),
    }


def _bins_public(loaded: AppConfig, raw: dict[str, Any]) -> dict[str, Any]:
    bins_raw = raw.get("bins") if isinstance(raw.get("bins"), dict) else {}
    if loaded.bins:
        streams = [
            {
                "label": s.label,
                "weekday": WEEKDAY_YAML[s.weekday],
                "every_weeks": s.every_weeks,
                "anchor": s.anchor,
                "color": s.color,
            }
            for s in loaded.bins.streams
        ]
        return {
            "enabled": True,
            "timezone": loaded.bins.timezone,
            "lead_days": loaded.bins.lead_days,
            "eve_before": loaded.bins.eve_before,
            "streams": streams,
        }
    streams = []
    for item in bins_raw.get("streams") or []:
        if not isinstance(item, dict):
            continue
        streams.append(
            {
                "label": str(item.get("label", ""))[:BIN_LABEL_MAX],
                "weekday": str(item.get("weekday", item.get("day", "wed"))),
                "every_weeks": int(item.get("every_weeks", item.get("every", 1)) or 1),
                "anchor": str(item.get("anchor", "") or ""),
                "color": parse_hex_color(item.get("color", "")),
            }
        )
    return {
        "enabled": bool(bins_raw.get("enabled", False)),
        "timezone": str(bins_raw.get("timezone", DEFAULT_TZ)),
        "lead_days": int(bins_raw.get("lead_days", 1)),
        "eve_before": bool(bins_raw.get("eve_before", True)),
        "streams": streams,
    }


def _tile_options(
    loaded: AppConfig,
    sensibo_devices: list[dict[str, str]],
    traffic_routes: list[dict[str, str]],
) -> list[dict[str, str]]:
    """Checkbox catalog for the display tile picker."""
    options: list[dict[str, str]] = []
    if loaded.weather:
        options.append({"id": "weather", "label": "Weather"})
    if loaded.bins:
        options.append({"id": "bins", "label": "Bin night (conditional)"})
    if loaded.sensibo or sensibo_devices:
        options.append({"id": "sensibo", "label": "Sensibo (first)"})
        for d in sensibo_devices:
            label = (d.get("label") or d.get("room") or "AC")[:LABEL_MAX]
            if label:
                options.append({"id": f"sensibo:{label}", "label": f"Sensibo · {label}"})
    if loaded.traffic or traffic_routes:
        options.append({"id": "traffic", "label": "Traffic (first)"})
        for r in traffic_routes:
            name = (r.get("name") or "")[:8]
            if name:
                options.append({"id": f"traffic:{name}", "label": f"Traffic · {name}"})
    if loaded.f1.enabled:
        options.append({"id": "f1", "label": "Next F1"})
    if loaded.countdown:
        options.append({"id": "countdown", "label": "Countdown (first)"})
        for c in loaded.countdown:
            options.append({"id": f"countdown:{c.label}", "label": f"Countdown · {c.label}"})
    # Always offer base ids so users can pre-select before enabling screens
    base = [
        ("weather", "Weather"),
        ("bins", "Bin night"),
        ("sensibo", "Sensibo"),
        ("traffic", "Traffic"),
        ("f1", "Next F1"),
        ("countdown", "Countdown"),
    ]
    seen = {o["id"] for o in options}
    for tid, label in base:
        if tid not in seen:
            options.append({"id": tid, "label": label})
    return options


