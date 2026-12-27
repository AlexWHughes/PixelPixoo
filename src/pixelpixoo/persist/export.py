"""Config export / import normalization."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any

from pixelpixoo.layout_norm import normalize_display, normalize_views
from pixelpixoo.secrets import secret_value

from .io import raw_yaml
from .public import public_config_dict

EXPORT_FORMAT = "pixelpixoo-config"
EXPORT_VERSION = 3
_IMPORT_DROP_KEYS = frozenset(
    {
        "tile_options",
        "google_maps_api_key_set",
        "google_maps_api_key_hint",
        "sensibo_api_key_set",
        "sensibo_api_key_hint",
        "session_options",
        "clear_google_maps_api_key",
        "clear_sensibo_api_key",
        "yaml",
        "format",
        "version",
        "exported_at",
    }
)

def export_config_bundle(form_payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Full portable backup of the **saved** config (UI shape + raw secrets).

    Prefer saving the live form via PUT ``/api/config`` first, then calling this
    (GET ``/api/config/export``). Optional ``form_payload`` still builds a bundle
    without writing disk — used as a fallback.
    """
    google = secret_value("GOOGLE_MAPS_API_KEY")
    sensibo = secret_value("SENSIBO_API_KEY")

    if form_payload and isinstance(form_payload, dict) and form_payload.get("pixoo_ip"):
        config = _export_config_from_form(form_payload, google=google, sensibo=sensibo)
        yaml_snapshot = None
    else:
        config = _export_config_from_saved(google=google, sensibo=sensibo)
        yaml_snapshot = raw_yaml()

    if not str(config.get("pixoo_ip", "")).strip():
        raise ValueError("pixoo_ip is required for export")

    bundle: dict[str, Any] = {
        "format": EXPORT_FORMAT,
        "version": EXPORT_VERSION,
        "exported_at": datetime.now(UTC).isoformat(),
        "config": config,
    }
    if yaml_snapshot is not None:
        bundle["yaml"] = yaml_snapshot
    return bundle


def _coerce_int(value: Any, default: int) -> int:
    """Parse an int; keep explicit 0; default on missing, empty, or invalid."""
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _weather_coords(weather: dict[str, Any]) -> dict[str, float]:
    """Return lat/lon to persist, or {} when no location was supplied."""
    lat_in = weather.get("latitude")
    lon_in = weather.get("longitude")
    if lat_in in (None, "") and lon_in in (None, ""):
        return {}
    try:
        lat = float(lat_in)
        lon = float(lon_in)
    except (TypeError, ValueError) as exc:
        raise ValueError("Weather latitude and longitude must be numbers") from exc
    if not math.isfinite(lat) or not math.isfinite(lon):
        raise ValueError("Weather latitude and longitude must be finite numbers")
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError(
            "Weather latitude must be in [-90, 90] and longitude in [-180, 180]"
        )
    return {"latitude": lat, "longitude": lon}


def _usable_secret(value: Any, fallback: str) -> str:
    if isinstance(value, str) and value.strip() and not value.startswith("••••"):
        return value.strip()
    return fallback


def _normalize_display_export(display: Any) -> dict[str, Any]:
    return normalize_display(display)


def _normalize_views_export(views: Any) -> list[dict[str, Any]]:
    return normalize_views(views)


def _export_config_from_form(
    form_payload: dict[str, Any], *, google: str, sensibo: str
) -> dict[str, Any]:
    config = dict(form_payload)
    for key in _IMPORT_DROP_KEYS:
        config.pop(key, None)

    f1 = config.get("f1")
    if isinstance(f1, dict):
        f1 = dict(f1)
        f1.pop("session_options", None)
        config["f1"] = f1

    config["display"] = _normalize_display_export(config.get("display"))
    config["views"] = _normalize_views_export(config.get("views"))
    config["countdown"] = [
        {"label": str(c.get("label", "")), "at": str(c.get("at", ""))}
        for c in (config.get("countdown") or [])
        if isinstance(c, dict) and c.get("label") and c.get("at")
    ]
    config["bins"] = dict(config.get("bins") or {}) if isinstance(config.get("bins"), dict) else {}
    config["schedule"] = (
        dict(config.get("schedule") or {})
        if isinstance(config.get("schedule"), dict)
        else {}
    )
    config["weather"] = (
        dict(config.get("weather") or {})
        if isinstance(config.get("weather"), dict)
        else {}
    )
    config["traffic"] = (
        dict(config.get("traffic") or {})
        if isinstance(config.get("traffic"), dict)
        else {}
    )
    sensibo_block = (
        dict(config.get("sensibo") or {})
        if isinstance(config.get("sensibo"), dict)
        else {}
    )
    # Explicit device pins must survive backup/restore
    devices = [
        d
        for d in (sensibo_block.get("devices") or [])
        if isinstance(d, dict) and (d.get("pod_id") or d.get("room") or d.get("label"))
    ]
    sensibo_block["devices"] = devices
    sensibo_block["auto_discover"] = not bool(devices)
    config["sensibo"] = sensibo_block
    config["google_maps_api_key"] = _usable_secret(
        config.get("google_maps_api_key"), google
    )
    config["sensibo_api_key"] = _usable_secret(config.get("sensibo_api_key"), sensibo)
    config["pixoo_ip"] = str(config.get("pixoo_ip") or "").strip()
    config["preview_mode"] = bool(config.get("preview_mode"))
    config["preview_dir"] = str(config.get("preview_dir") or "/preview")
    config["enable_f1"] = bool(config.get("enable_f1", True))
    config["enable_countdown"] = bool(config.get("enable_countdown", True))
    config["rotate_seconds"] = float(config.get("rotate_seconds", 18))
    config["brightness"] = int(config.get("brightness", 80))
    return config


def _export_config_from_saved(*, google: str, sensibo: str) -> dict[str, Any]:
    """Build export payload from on-disk YAML + live secrets (source of truth)."""
    pub = public_config_dict()
    raw = raw_yaml()
    f1 = dict(pub.get("f1") or {})
    f1.pop("session_options", None)

    # Prefer raw YAML for layout/views so nothing is lost through UI shaping
    display = _normalize_display_export(raw.get("display") or pub.get("display"))
    views = _normalize_views_export(raw.get("views") if "views" in raw else pub.get("views"))

    weather = dict(pub.get("weather") or {})
    if isinstance(raw.get("weather"), dict):
        # Keep enabled flag + coords from disk when present
        weather = {**weather, **{k: v for k, v in raw["weather"].items() if k != "api_key"}}

    traffic = dict(pub.get("traffic") or {})
    if isinstance(raw.get("traffic"), dict):
        traffic["enabled"] = raw["traffic"].get("enabled", traffic.get("enabled", True))
        if raw["traffic"].get("routes") is not None:
            traffic["routes"] = raw["traffic"]["routes"]

    sensibo_block = dict(pub.get("sensibo") or {})
    if isinstance(raw.get("sensibo"), dict):
        sensibo_block = {
            **sensibo_block,
            **{k: v for k, v in raw["sensibo"].items() if k != "api_key"},
        }
    devices = [
        d
        for d in (sensibo_block.get("devices") or [])
        if isinstance(d, dict)
    ]
    sensibo_block["devices"] = devices
    sensibo_block["auto_discover"] = not bool(devices)

    bins = dict(pub.get("bins") or {})
    if isinstance(raw.get("bins"), dict):
        bins = {**bins, **raw["bins"]}

    schedule = dict(pub.get("schedule") or {})
    if isinstance(raw.get("schedule"), dict):
        schedule = {**schedule, **raw["schedule"]}

    countdown = pub.get("countdown") or []
    if isinstance(raw.get("countdown"), list):
        countdown = raw["countdown"]

    return {
        "pixoo_ip": str(raw.get("pixoo_ip") or pub.get("pixoo_ip") or "").strip(),
        "rotate_seconds": raw.get("rotate_seconds", pub.get("rotate_seconds", 18)),
        "brightness": raw.get("brightness", pub.get("brightness", 80)),
        "preview_mode": bool(pub.get("preview_mode")),
        "preview_dir": pub.get("preview_dir") or "/preview",
        "enable_f1": bool(raw.get("enable_f1", pub.get("enable_f1", True))),
        "enable_countdown": bool(
            raw.get("enable_countdown", pub.get("enable_countdown", True))
        ),
        "f1": f1 if not isinstance(raw.get("f1"), dict) else {**f1, **raw["f1"]},
        "weather": weather,
        "traffic": traffic,
        "sensibo": sensibo_block,
        "countdown": countdown,
        "bins": bins,
        "display": display,
        "views": views,
        "schedule": schedule,
        "google_maps_api_key": google,
        "sensibo_api_key": sensibo,
    }


def normalize_import_payload(body: dict[str, Any]) -> dict[str, Any]:
    """Accept a bundle or a raw UI-shaped config object."""
    if not isinstance(body, dict):
        raise ValueError("Import payload must be a JSON object")

    if body.get("format") == EXPORT_FORMAT:
        config = body.get("config")
        if not isinstance(config, dict):
            # Fall back to yaml snapshot + secrets if present
            if isinstance(body.get("yaml"), dict):
                config = _payload_from_yaml_snapshot(
                    body["yaml"],
                    google=str(body.get("google_maps_api_key") or ""),
                    sensibo=str(body.get("sensibo_api_key") or ""),
                )
            else:
                raise ValueError("Bundle missing config object")
        else:
            config = dict(config)
            # Fill gaps from yaml snapshot when config is partial
            if isinstance(body.get("yaml"), dict):
                config = _merge_yaml_into_config(config, body["yaml"])
        payload = config
    elif "config" in body and isinstance(body.get("config"), dict) and "pixoo_ip" not in body:
        payload = dict(body["config"])
    else:
        payload = dict(body)

    for key in _IMPORT_DROP_KEYS:
        payload.pop(key, None)

    f1 = payload.get("f1")
    if isinstance(f1, dict):
        f1 = dict(f1)
        f1.pop("session_options", None)
        payload["f1"] = f1

    if "display" in payload:
        payload["display"] = _normalize_display_export(payload.get("display"))
    if "views" in payload:
        payload["views"] = _normalize_views_export(payload.get("views"))

    sensibo_block = payload.get("sensibo")
    if isinstance(sensibo_block, dict):
        sensibo_block = dict(sensibo_block)
        devices = [
            d
            for d in (sensibo_block.get("devices") or [])
            if isinstance(d, dict) and (d.get("pod_id") or d.get("room") or d.get("label"))
        ]
        sensibo_block["devices"] = devices
        # Never wipe pinned devices during restore
        sensibo_block["auto_discover"] = not bool(devices)
        payload["sensibo"] = sensibo_block

    # Full replace for secrets when keys are present (empty ⇒ clear)
    if "google_maps_api_key" in payload:
        key = payload.get("google_maps_api_key")
        if not (isinstance(key, str) and key.strip() and not str(key).startswith("••••")):
            payload["clear_google_maps_api_key"] = True
            payload["google_maps_api_key"] = ""
    if "sensibo_api_key" in payload:
        key = payload.get("sensibo_api_key")
        if not (isinstance(key, str) and key.strip() and not str(key).startswith("••••")):
            payload["clear_sensibo_api_key"] = True
            payload["sensibo_api_key"] = ""

    if not str(payload.get("pixoo_ip", "")).strip():
        raise ValueError("Import config requires pixoo_ip")
    return payload


def _merge_yaml_into_config(config: dict[str, Any], yaml_data: dict[str, Any]) -> dict[str, Any]:
    """Ensure display/views/screens from yaml fill any holes in config."""
    merged = dict(config)
    if not merged.get("display") and yaml_data.get("display"):
        merged["display"] = yaml_data["display"]
    if not merged.get("views") and yaml_data.get("views") is not None:
        merged["views"] = yaml_data["views"]
    for key in (
        "weather",
        "traffic",
        "sensibo",
        "countdown",
        "bins",
        "schedule",
        "f1",
        "enable_f1",
        "enable_countdown",
        "rotate_seconds",
        "brightness",
        "pixoo_ip",
    ):
        if (key not in merged or merged[key] in (None, {}, [])) and key in yaml_data:
            merged[key] = yaml_data[key]
    return merged


def _payload_from_yaml_snapshot(
    yaml_data: dict[str, Any], *, google: str, sensibo: str
) -> dict[str, Any]:
    return {
        "pixoo_ip": str(yaml_data.get("pixoo_ip") or "").strip(),
        "rotate_seconds": yaml_data.get("rotate_seconds", 18),
        "brightness": yaml_data.get("brightness", 80),
        "preview_mode": False,
        "preview_dir": "/preview",
        "enable_f1": bool(yaml_data.get("enable_f1", True)),
        "enable_countdown": bool(yaml_data.get("enable_countdown", True)),
        "f1": yaml_data.get("f1") or {},
        "weather": yaml_data.get("weather") or {},
        "traffic": yaml_data.get("traffic") or {},
        "sensibo": yaml_data.get("sensibo") or {},
        "countdown": yaml_data.get("countdown") or [],
        "bins": yaml_data.get("bins") or {},
        "display": yaml_data.get("display") or {},
        "views": yaml_data.get("views") or [],
        "schedule": yaml_data.get("schedule") or {},
        "google_maps_api_key": google,
        "sensibo_api_key": sensibo,
    }


