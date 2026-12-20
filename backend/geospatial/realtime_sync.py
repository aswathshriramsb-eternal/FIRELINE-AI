"""Real-time zero-cost telemetry sync from Open-Meteo (Weather + Air Quality) and NASA FIRMS."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import HORIZON_STEPS, ROOT_DIR
from backend.core.intelligence import sync_firms_detections

NILGIRIS_RAW_DIR = ROOT_DIR / "data" / "raw" / "nilgiris"
NILGIRIS_PROC_DIR = ROOT_DIR / "data" / "processed" / "nilgiris"
WEATHER_JSON_PATH = NILGIRIS_RAW_DIR / "open_meteo_ooty_coonoor.json"
AQI_JSON_PATH = NILGIRIS_RAW_DIR / "open_meteo_aqi_ooty_coonoor.json"
WEATHER_NPZ_PATH = NILGIRIS_PROC_DIR / "weather.npz"


def _fetch_json(url: str, timeout: int = 12) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _build_10min_series(hourly: dict[str, Any]) -> dict[str, np.ndarray]:
    temps = np.asarray([float(v if v is not None else 18.0) for v in hourly.get("temperature_2m", [])], dtype=np.float32)
    hums = np.asarray([float(v if v is not None else 55.0) for v in hourly.get("relative_humidity_2m", [])], dtype=np.float32)
    speeds = np.asarray([float(v if v is not None else 2.0) for v in hourly.get("wind_speed_10m", [])], dtype=np.float32)
    # Open-Meteo wind_direction_10m is meteorological FROM direction; simulation uses wind_to_deg = (from + 180) % 360
    from_deg = np.asarray([float(v if v is not None else 240.0) for v in hourly.get("wind_direction_10m", [])], dtype=np.float32)

    n_hours = min(len(temps), len(hums), len(speeds), len(from_deg))
    if n_hours < 2:
        raise ValueError("Insufficient Open-Meteo hourly rows to build 10-min timeline.")

    n_steps = HORIZON_STEPS + 1  # 145 points = 24 hours
    src_t = np.arange(n_hours, dtype=np.float32) * 60.0
    dst_t = np.arange(n_steps, dtype=np.float32) * 10.0

    # Unwrap angular interpolation on unit circle
    to_rad = np.radians((from_deg[:n_hours] + 180.0) % 360.0)
    cos_i = np.interp(dst_t, src_t, np.cos(to_rad))
    sin_i = np.interp(dst_t, src_t, np.sin(to_rad))
    to_deg_10m = (np.degrees(np.arctan2(sin_i, cos_i)) + 360.0) % 360.0

    return {
        "speed": np.clip(np.interp(dst_t, src_t, speeds[:n_hours]), 0.0, 35.0).astype(np.float32),
        "to_deg": to_deg_10m.astype(np.float32),
        "temp": np.clip(np.interp(dst_t, src_t, temps[:n_hours]), -5.0, 55.0).astype(np.float32),
        "hum": np.clip(np.interp(dst_t, src_t, hums[:n_hours]), 5.0, 100.0).astype(np.float32),
    }


def sync_realtime_weather_and_aqi(
    lat: float = 11.42355,
    lon: float = 76.684494,
    include_firms: bool = True,
) -> dict[str, Any]:
    """Fetch live Open-Meteo Weather, Open-Meteo Air Quality, and optional NASA FIRMS hotspots."""
    NILGIRIS_RAW_DIR.mkdir(parents=True, exist_ok=True)
    NILGIRIS_PROC_DIR.mkdir(parents=True, exist_ok=True)

    result: dict[str, Any] = {
        "synced_at_utc": datetime.now(timezone.utc).isoformat(),
        "latitude": lat,
        "longitude": lon,
        "weather_synced": False,
        "aqi_synced": False,
        "firms_synced": False,
        "series": None,
        "current_weather": None,
        "current_aqi": None,
        "firms": None,
        "errors": [],
    }

    # 1. Open-Meteo Live Weather + Boundary Layer Height
    wx_params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation",
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,boundary_layer_height",
            "wind_speed_unit": "ms",
            "timezone": "Asia/Kolkata",
            "forecast_days": 2,
        }
    )
    try:
        wx_json = _fetch_json(f"https://api.open-meteo.com/v1/forecast?{wx_params}")
        WEATHER_JSON_PATH.write_text(json.dumps(wx_json, indent=2), encoding="utf-8")
        series = _build_10min_series(wx_json.get("hourly", {}))
        # Seed step 0 cleanly from exact live current observation if present
        cur = wx_json.get("current", {})
        if cur:
            if cur.get("wind_speed_10m") is not None:
                series["speed"][0] = float(cur["wind_speed_10m"])
            if cur.get("wind_direction_10m") is not None:
                series["to_deg"][0] = float((float(cur["wind_direction_10m"]) + 180.0) % 360.0)
            if cur.get("temperature_2m") is not None:
                series["temp"][0] = float(cur["temperature_2m"])
            if cur.get("relative_humidity_2m") is not None:
                series["hum"][0] = float(cur["relative_humidity_2m"])
        if WEATHER_NPZ_PATH.parent.exists():
            np.savez_compressed(WEATHER_NPZ_PATH, **series)
        result["weather_synced"] = True
        result["series"] = series
        result["current_weather"] = cur
    except Exception as exc:
        result["errors"].append(f"Open-Meteo weather sync error: {exc}")

    # 2. Open-Meteo Live Air Quality (PM2.5, PM10, US AQI)
    aqi_params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "pm2_5,pm10,us_aqi,european_aqi",
            "timezone": "Asia/Kolkata",
            "forecast_days": 1,
        }
    )
    try:
        aqi_json = _fetch_json(f"https://air-quality-api.open-meteo.com/v1/air-quality?{aqi_params}")
        blh_vals = []
        if WEATHER_JSON_PATH.exists():
            w_cached = json.loads(WEATHER_JSON_PATH.read_text(encoding="utf-8"))
            blh_vals = [v for v in w_cached.get("hourly", {}).get("boundary_layer_height", []) if v is not None]
        payload = {
            "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
            "latitude": lat,
            "longitude": lon,
            "source": "Open-Meteo Air Quality & Forecast API (zero-key)",
            "current": aqi_json.get("current", {}),
            "boundary_layer_height_m": round(float(blh_vals[0]), 1) if blh_vals else None,
        }
        AQI_JSON_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        result["aqi_synced"] = True
        result["current_aqi"] = payload
    except Exception as exc:
        result["errors"].append(f"Open-Meteo AQI sync error: {exc}")

    # 3. Optional NASA FIRMS live sync
    if include_firms:
        firms_res = sync_firms_detections(days=5)
        result["firms"] = firms_res
        result["firms_synced"] = bool(firms_res.get("synced"))

    return result


def get_cached_realtime_status() -> dict[str, Any]:
    wx_cur: dict[str, Any] | None = None
    if WEATHER_JSON_PATH.exists():
        try:
            wx_json = json.loads(WEATHER_JSON_PATH.read_text(encoding="utf-8"))
            wx_cur = wx_json.get("current") or {
                "time": (wx_json.get("hourly", {}).get("time") or [None])[0],
                "temperature_2m": (wx_json.get("hourly", {}).get("temperature_2m") or [None])[0],
                "relative_humidity_2m": (wx_json.get("hourly", {}).get("relative_humidity_2m") or [None])[0],
                "wind_speed_10m": (wx_json.get("hourly", {}).get("wind_speed_10m") or [None])[0],
                "wind_direction_10m": (wx_json.get("hourly", {}).get("wind_direction_10m") or [None])[0],
            }
        except Exception:
            wx_cur = None

    aqi_cur: dict[str, Any] | None = None
    if AQI_JSON_PATH.exists():
        try:
            aqi_cur = json.loads(AQI_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            aqi_cur = None

    return {
        "weather_cached": WEATHER_JSON_PATH.exists(),
        "current_weather": wx_cur,
        "aqi_cached": AQI_JSON_PATH.exists(),
        "current_aqi": aqi_cur,
    }
