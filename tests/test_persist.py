"""Tests for persist apply / export / import and legacy feature flags."""

from __future__ import annotations

from pathlib import Path

import yaml

from pixelpixoo.config import load_config
from pixelpixoo.persist import (
    apply_config_payload,
    export_config_bundle,
    normalize_import_payload,
    public_config_dict,
)


def _write_minimal(tmp_path: Path, extra: dict | None = None) -> None:
    data = {
        "pixoo_ip": "192.168.1.50",
        "weather": {"latitude": -33.86, "longitude": 151.2, "timezone": "UTC"},
    }
    if extra:
        data.update(extra)
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")


def test_legacy_enable_f1_maps_to_f1_enabled(tmp_path: Path) -> None:
    _write_minimal(
        tmp_path,
        {"enable_f1": False, "f1": {"mode": "next"}},
    )
    cfg = load_config()
    assert cfg.f1.enabled is False
    assert cfg.enable_f1 is False


def test_f1_enabled_wins_over_legacy_enable_f1(tmp_path: Path) -> None:
    _write_minimal(
        tmp_path,
        {"enable_f1": True, "f1": {"enabled": False}},
    )
    cfg = load_config()
    assert cfg.f1.enabled is False


def test_countdown_nested_enabled(tmp_path: Path) -> None:
    _write_minimal(
        tmp_path,
        {
            "countdown": {
                "enabled": False,
                "items": [{"label": "TRIP", "at": "2030-01-01T00:00:00Z"}],
            }
        },
    )
    cfg = load_config()
    assert cfg.enable_countdown is False
    assert len(cfg.countdown) == 1


def test_apply_put_roundtrip(tmp_path: Path) -> None:
    _write_minimal(tmp_path)
    payload = {
        "pixoo_ip": "192.168.1.60",
        "rotate_seconds": 20,
        "brightness": 70,
        "enable_f1": False,
        "enable_countdown": True,
        "f1": {"enabled": False, "sessions": ["race"], "mode": "next"},
        "weather": {
            "enabled": True,
            "latitude": -33.9,
            "longitude": 151.1,
            "timezone": "Australia/Sydney",
            "label": "HOME",
            "forecast_days": 3,
            "show_current": True,
            "show_forecast": True,
        },
        "traffic": {"enabled": False, "routes": []},
        "sensibo": {"enabled": False, "devices": []},
        "countdown": [{"label": "HOL", "at": "2031-01-01T00:00:00+11:00"}],
        "bins": {"enabled": False, "streams": []},
        "display": {
            "text_scale": "compact",
            "layout": "focus",
            "show_header": True,
            "show_borders": True,
            "tiles": [],
            "row_pattern": [],
        },
        "views": [],
        "schedule": {"enabled": False, "windows": []},
        "preview_mode": False,
    }
    cfg = apply_config_payload(payload)
    assert cfg.pixoo_ip == "192.168.1.60"
    assert cfg.f1.enabled is False
    assert cfg.weather is not None
    assert cfg.weather.forecast_days == 3
    assert len(cfg.countdown) == 1

    pub = public_config_dict(cfg)
    assert pub["enable_f1"] is False
    assert pub["f1"]["enabled"] is False
    assert pub["weather"]["forecast_days"] == 3


def test_export_import_roundtrip(tmp_path: Path) -> None:
    _write_minimal(
        tmp_path,
        {
            "enable_f1": True,
            "f1": {"enabled": True, "mode": "list"},
            "countdown": [{"label": "X", "at": "2032-06-01T12:00:00Z"}],
        },
    )
    bundle = export_config_bundle()
    assert bundle["format"] == "pixelpixoo-config"
    assert bundle["config"]["pixoo_ip"] == "192.168.1.50"

    normalized = normalize_import_payload(bundle)
    assert normalized["pixoo_ip"] == "192.168.1.50"
    cfg = apply_config_payload(normalized)
    assert cfg.f1.mode == "list"
    assert len(cfg.countdown) == 1
