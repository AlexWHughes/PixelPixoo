"""Apply UI config payloads to YAML + .env."""

from __future__ import annotations

from typing import Any

from pixelpixoo.config import (
    COUNTDOWN_LABEL_MAX,
    F1_SESSION_IDS,
    LABEL_MAX,
    AppConfig,
    load_config,
)
from pixelpixoo.layout_norm import parse_row_pattern
from pixelpixoo.pixoo_client import require_lan_ipv4
from pixelpixoo.renderer import parse_hex_color
from pixelpixoo.schedule import DEFAULT_TZ
from pixelpixoo.screens.bins import LABEL_MAX as BIN_LABEL_MAX
from pixelpixoo.secrets import write_env_updates

from .export import _coerce_int, _weather_coords
from .io import save_yaml


def apply_config_payload(payload: dict[str, Any]) -> AppConfig:
    """Write YAML + optional secrets from UI payload, then reload."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be an object")

    rotate = float(payload.get("rotate_seconds", 18))
    brightness = int(payload.get("brightness", 80))
    enable_countdown = bool(payload.get("enable_countdown", True))
    pixoo_ip = require_lan_ipv4(str(payload.get("pixoo_ip", "")).strip())
    f1_payload = payload.get("f1") or {}
    f1_enabled = bool(
        f1_payload.get("enabled", payload.get("enable_f1", True))
    ) if isinstance(f1_payload, dict) else bool(payload.get("enable_f1", True))

    yaml_data: dict[str, Any] = {
        "pixoo_ip": pixoo_ip,
        "rotate_seconds": max(15.0, rotate),
        "brightness": max(0, min(100, brightness)),
        "enable_f1": f1_enabled,  # legacy mirror
        "enable_countdown": enable_countdown,
    }

    weather = payload.get("weather") or {}
    forecast_days = max(1, min(7, _coerce_int(weather.get("forecast_days"), 1)))
    yaml_data["weather"] = {
        "enabled": bool(weather.get("enabled", True)),
        **_weather_coords(weather if isinstance(weather, dict) else {}),
        "label": str(weather.get("label", "HOME"))[:LABEL_MAX],
        "timezone": str(weather.get("timezone", "UTC")),
        "forecast_days": forecast_days,
        "show_current": bool(weather.get("show_current", True)),
        "show_forecast": bool(weather.get("show_forecast", forecast_days > 1)),
    }

    f1 = f1_payload if isinstance(f1_payload, dict) else {}
    sessions = [
        str(s).lower().strip()
        for s in (f1.get("sessions") or [])
        if str(s).lower().strip() in F1_SESSION_IDS
    ]
    yaml_data["f1"] = {
        "enabled": f1_enabled,
        "sessions": sessions or list(F1_SESSION_IDS),
        "mode": str(f1.get("mode", "next")),
        "show_countdown": bool(f1.get("show_countdown", True)),
        "show_datetime": bool(f1.get("show_datetime", True)),
        "show_race_name": bool(f1.get("show_race_name", True)),
        "show_country": bool(f1.get("show_country", True)),
    }
    yaml_data["enable_f1"] = yaml_data["f1"]["enabled"]

    traffic = payload.get("traffic") or {}
    routes_in = traffic.get("routes") or []
    routes = []
    for r in routes_in:
        if not isinstance(r, dict):
            continue
        name = str(r.get("name", "")).strip()[:8]
        origin = str(r.get("origin", "")).strip()
        destination = str(r.get("destination", "")).strip()
        if name and origin and destination:
            routes.append({"name": name, "origin": origin, "destination": destination})
    yaml_data["traffic"] = {
        "enabled": bool(traffic.get("enabled", False)),
        "routes": routes,
    }

    sensibo = payload.get("sensibo") or {}
    devices = []
    for d in sensibo.get("devices") or []:
        if not isinstance(d, dict):
            continue
        devices.append(
            {
                "label": str(d.get("label", ""))[:LABEL_MAX],
                "pod_id": str(d.get("pod_id", "")),
                "room": str(d.get("room", "")),
            }
        )
    # auto_discover with no pins ⇒ empty list; explicit devices always kept
    if devices:
        pass
    elif sensibo.get("auto_discover", True):
        devices = []
    yaml_data["sensibo"] = {
        "enabled": bool(sensibo.get("enabled", True)),
        "devices": devices,
        "show_temp": bool(sensibo.get("show_temp", True)),
        "show_humidity": bool(sensibo.get("show_humidity", True)),
        "show_power": bool(sensibo.get("show_power", True)),
        "show_mode": bool(sensibo.get("show_mode", True)),
        "show_target": bool(sensibo.get("show_target", True)),
        "show_room": bool(sensibo.get("show_room", True)),
    }

    countdown = []
    for item in payload.get("countdown") or []:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label", "")).strip()[:COUNTDOWN_LABEL_MAX]
        at = str(item.get("at", "")).strip()
        if label and at:
            countdown.append({"label": label, "at": at})
    yaml_data["countdown"] = countdown

    bins = payload.get("bins") or {}
    bin_streams = []
    for item in bins.get("streams") or []:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label", "")).strip().upper()[:BIN_LABEL_MAX]
        weekday = str(item.get("weekday", item.get("day", ""))).strip().lower()
        if not label or not weekday:
            continue
        every = max(1, min(8, int(item.get("every_weeks", item.get("every", 1)) or 1)))
        anchor = str(item.get("anchor", "") or "").strip()[:10]
        color = parse_hex_color(item.get("color", ""))
        entry: dict[str, Any] = {
            "label": label,
            "weekday": weekday,
            "every_weeks": every,
        }
        if anchor:
            entry["anchor"] = anchor
        if color:
            entry["color"] = color
        bin_streams.append(entry)
    yaml_data["bins"] = {
        "enabled": bool(bins.get("enabled", False)),
        "timezone": str(bins.get("timezone", DEFAULT_TZ)),
        "lead_days": max(0, min(6, int(bins.get("lead_days", 1)))),
        "eve_before": bool(bins.get("eve_before", True)),
        "streams": bin_streams,
    }

    display = payload.get("display") or {}
    tiles = [
        str(t).strip()
        for t in (display.get("tiles") or [])
        if str(t).strip()
    ]
    row_pattern = parse_row_pattern(display.get("row_pattern"))
    yaml_data["display"] = {
        "text_scale": str(display.get("text_scale", "normal")),
        "layout": str(display.get("layout", "focus")),
        "show_header": bool(display.get("show_header", True)),
        "show_borders": bool(display.get("show_borders", True)),
        "tiles": tiles,
        "row_pattern": row_pattern,
    }

    views_out = []
    for item in payload.get("views") or []:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        view_pattern = parse_row_pattern(item.get("row_pattern"))
        views_out.append(
            {
                "name": str(item["name"])[:10],
                "layout": str(item.get("layout", "list")),
                "text_scale": str(item.get("text_scale", display.get("text_scale", "compact"))),
                "show_header": bool(item.get("show_header", True)),
                "show_borders": bool(item.get("show_borders", display.get("show_borders", True))),
                "tiles": [
                    str(t).strip()
                    for t in (item.get("tiles") or [])
                    if str(t).strip()
                ],
                "row_pattern": view_pattern,
            }
        )
    yaml_data["views"] = views_out

    schedule = payload.get("schedule") or {}
    windows = []
    for item in schedule.get("windows") or []:
        if not isinstance(item, dict):
            continue
        start = str(item.get("start", "")).strip()
        end = str(item.get("end", "")).strip()
        if not start or not end:
            continue
        days = item.get("days") or ["all"]
        if isinstance(days, str):
            days = [d.strip() for d in days.split(",") if d.strip()]
        windows.append({"days": days, "start": start, "end": end})
    yaml_data["schedule"] = {
        "enabled": bool(schedule.get("enabled", False)),
        "timezone": str(schedule.get("timezone", DEFAULT_TZ)),
        "outside": str(schedule.get("outside", "off")),
        "follow_sun": bool(schedule.get("follow_sun", False)),
        "sun_pad_minutes": max(
            0, min(180, _coerce_int(schedule.get("sun_pad_minutes"), 20))
        ),
        "follow_sensibo": bool(schedule.get("follow_sensibo", False)),
        "windows": windows,
    }

    save_yaml(yaml_data)

    env_updates: dict[str, str | None] = {
        "PIXOO_IP": pixoo_ip,
    }

    # Secrets: omit / null / empty string with keep_secrets => unchanged;
    # explicit new value updates; clear_google / clear_sensibo flags wipe.
    if payload.get("clear_google_maps_api_key"):
        env_updates["GOOGLE_MAPS_API_KEY"] = ""
    elif "google_maps_api_key" in payload:
        key = payload.get("google_maps_api_key")
        if isinstance(key, str) and key.strip() and not key.startswith("••••"):
            env_updates["GOOGLE_MAPS_API_KEY"] = key.strip()

    if payload.get("clear_sensibo_api_key"):
        env_updates["SENSIBO_API_KEY"] = ""
    elif "sensibo_api_key" in payload:
        key = payload.get("sensibo_api_key")
        if isinstance(key, str) and key.strip() and not key.startswith("••••"):
            env_updates["SENSIBO_API_KEY"] = key.strip()

    if payload.get("preview_mode"):
        env_updates["PIXELPIXOO_PREVIEW"] = str(
            payload.get("preview_dir") or "/preview"
        )
    else:
        env_updates["PIXELPIXOO_PREVIEW"] = ""

    write_env_updates(env_updates)
    return load_config()


