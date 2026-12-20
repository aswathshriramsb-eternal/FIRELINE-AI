"""Phase 5 & Phase 9 Advanced Simulation Intelligence Modules.

Provides:
- Satellite fire detection status / offline CSV reader (NASA FIRMS, no fabricated detections)
- Simplified wind-advected smoke dispersion estimate
- OSM water-resource proximity analysis
- Demonstration-level evacuation planning support (OSM settlements & road corridors)
- Firebreak effectiveness comparison (identical seed baseline vs. firebreak)
- Monte Carlo environmental uncertainty ensemble
- FIRELINE ALERT decoupled 12-field payload builder & optional HTTP emitter
"""
from __future__ import annotations

import csv
import json
import math
import os
import urllib.request
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import uuid4

import numpy as np

from backend.core.config import GRID_SIZE, ROOT_DIR, STATE_BURNED, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest

DISTRICT_RAW_DIR = ROOT_DIR / "data" / "raw" / "nilgiris_district"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


@lru_cache(maxsize=1)
def _load_osm_places() -> list[dict[str, Any]]:
    path = DISTRICT_RAW_DIR / "nilgiris_places_raw.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        name = tags.get("name")
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if name and lat is not None and lon is not None:
            out.append({
                "name": str(name),
                "place_type": str(tags.get("place", "settlement")),
                "lat": float(lat),
                "lon": float(lon),
            })
    return out


@lru_cache(maxsize=1)
def _load_osm_water() -> list[dict[str, Any]]:
    path = DISTRICT_RAW_DIR / "nilgiris_water_raw.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if (lat is None or lon is None) and "bounds" in el:
            b = el["bounds"]
            lat = 0.5 * (float(b["minlat"]) + float(b["maxlat"]))
            lon = 0.5 * (float(b["minlon"]) + float(b["maxlon"]))
        elif (lat is None or lon is None) and el.get("geometry"):
            g0 = el["geometry"][0]
            lat, lon = g0.get("lat"), g0.get("lon")
        if lat is None or lon is None:
            continue
        wtype = tags.get("waterway") or tags.get("natural") or "water"
        name = tags.get("name") or f"Unnamed {wtype}"
        out.append({
            "name": str(name),
            "water_type": str(wtype),
            "lat": float(lat),
            "lon": float(lon),
        })
    return out


def sync_firms_detections(
    days: int = 5,
    sensor: str = "VIIRS_SNPP_NRT",
    bbox: str = "76.23,11.18,77.02,11.71",
) -> dict[str, Any]:
    """Fetch real Nilgiris CSV hotspots from NASA FIRMS using server-side NASA_FIRMS_MAP_KEY."""
    key = os.environ.get("NASA_FIRMS_MAP_KEY", "").strip()
    firms_csv = ROOT_DIR / "data" / "raw" / "nilgiris" / "firms_detections.csv"
    if not key:
        return {
            "synced": False,
            "api_key_configured": False,
            "error": "NASA_FIRMS_MAP_KEY is not configured in server environment or .env.",
        }
    safe_days = max(1, min(int(days), 10))
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{sensor}/{bbox}/{safe_days}"
    last_err = "NASA FIRMS request failed"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/2.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw_csv = resp.read().decode("utf-8", errors="replace").strip()
            if not raw_csv or "latitude" not in raw_csv.splitlines()[0]:
                return {
                    "synced": False,
                    "api_key_configured": True,
                    "error": f"Unexpected NASA FIRMS response: {raw_csv[:160].replace(key, '***')}",
                }
            firms_csv.parent.mkdir(parents=True, exist_ok=True)
            firms_csv.write_text(raw_csv + "\n", encoding="utf-8")
            data = get_satellite_detections()
            return {"synced": True, "sensor": sensor, "days": safe_days, "bbox": bbox, **data}
        except Exception as exc:
            last_err = str(exc).replace(key, "***")
            if attempt < 2:
                import time
                time.sleep(0.5 * (attempt + 1))
    return {"synced": False, "api_key_configured": True, "error": last_err}


def get_satellite_detections(live: bool = False) -> dict[str, Any]:
    """Read locally imported NASA FIRMS CSV (or fetch live when live=True); never fabricate detections."""
    if live:
        sync_res = sync_firms_detections()
        if sync_res.get("synced"):
            return sync_res
    firms_csv = ROOT_DIR / "data" / "raw" / "nilgiris" / "firms_detections.csv"
    has_key = bool(os.environ.get("NASA_FIRMS_MAP_KEY", "").strip())
    detections: list[dict[str, Any]] = []
    if firms_csv.exists():
        with firms_csv.open("r", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if "latitude" in row and "longitude" in row:
                    detections.append({
                        "latitude": float(row["latitude"]),
                        "longitude": float(row["longitude"]),
                        "acq_date": row.get("acq_date", ""),
                        "acq_time": row.get("acq_time", ""),
                        "confidence": row.get("confidence", "unknown"),
                        "frp_mw": float(row["frp"]) if row.get("frp") else None,
                        "source": "NASA FIRMS",
                    })
    note = (
        "Loaded from local NASA FIRMS CSV."
        if firms_csv.exists()
        else (
            "NASA_FIRMS_MAP_KEY configured; call ?live=true or POST /api/model08/sync-firms to fetch Nilgiris hotspots."
            if has_key
            else "No local NASA FIRMS CSV imported and no NASA_FIRMS_MAP_KEY configured; returning empty observation list without fabricating detections."
        )
    )
    return {
        "source": "NASA FIRMS",
        "is_satellite_observation": True,
        "local_csv_present": firms_csv.exists(),
        "api_key_configured": has_key,
        "count": len(detections),
        "detections": detections[:200],
        "note": note,
    }


def estimate_smoke_dispersion(forest: VirtualForest, wx: WeatherPoint) -> dict[str, Any]:
    """Simplified wind-advected Gaussian-like smoke plume concentration estimate [0, 1]."""
    burning = forest.fire_state == STATE_BURNING
    if not burning.any():
        return {
            "is_estimate": True,
            "disclaimer": "SIMPLIFIED SMOKE ESTIMATE — not an operational air-quality forecast.",
            "active_sources": 0,
            "max_concentration": 0.0,
            "affected_cells_gt_0_1": 0,
            "concentration_grid": np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32).tolist(),
        }

    by, bx = np.where(burning)
    intens = forest.fire_intensity[burning]
    theta = math.radians(wx.to_deg)
    ex, ny = math.sin(theta), math.cos(theta)  # unit wind vector in (x=east, y=-north)
    yy, xx = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
    plume = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

    sigma_cross = max(1.4, 2.6 - 0.08 * wx.speed_ms)
    reach_cells = max(3.0, 3.0 + 1.1 * wx.speed_ms)

    for sy, sx, q in zip(by, bx, intens):
        dx = xx - sx
        dy = sy - yy  # positive northward
        along = dx * ex + dy * ny
        cross = -dx * ny + dy * ex
        mask = along >= -0.5
        decay = np.exp(-np.maximum(along, 0.0) / reach_cells) * np.exp(-(cross ** 2) / (2.0 * sigma_cross ** 2))
        plume += np.where(mask, float(q) * decay, 0.0).astype(np.float32)

    max_c = float(plume.max())
    if max_c > 0:
        plume = np.clip(plume / max(max_c, 1.0), 0.0, 1.0)

    return {
        "is_estimate": True,
        "disclaimer": "SIMPLIFIED SMOKE ESTIMATE — not an operational air-quality forecast.",
        "active_sources": int(len(by)),
        "wind_speed_ms": round(float(wx.speed_ms), 2),
        "wind_to_deg": round(float(wx.to_deg), 1),
        "max_concentration": round(float(plume.max()), 3),
        "affected_cells_gt_0_1": int((plume > 0.1).sum()),
        "concentration_grid": np.round(plume, 3).tolist(),
    }


def analyze_water_resources(center_lat: float, center_lon: float, limit: int = 8) -> dict[str, Any]:
    """Nearest mapped OSM water bodies relative to incident/study center."""
    items = _load_osm_water()
    ranked = sorted(
        (
            {
                **w,
                "distance_km": round(_haversine_km(center_lat, center_lon, w["lat"], w["lon"]), 2),
            }
            for w in items
        ),
        key=lambda d: d["distance_km"],
    )[:limit]
    return {
        "source": "OpenStreetMap (cached nilgiris_water_raw.json)",
        "total_mapped_features": len(items),
        "nearest_water_bodies": ranked,
        "caveat": "Not every mapped water body is seasonally active, road-accessible, or suitable for firefighting drafts.",
    }


def analyze_evacuation_support(
    center_lat: float,
    center_lon: float,
    wind_to_deg: float,
    limit: int = 6,
) -> dict[str, Any]:
    """Demonstration-level evacuation exposure and egress bearing estimates using cached OSM places."""
    places = _load_osm_places()
    # Recommended egress is perpendicular / upwind of fire-spread vector
    safe_bearing_deg = (wind_to_deg + 180.0) % 360.0
    alt_bearing_deg = (wind_to_deg + 90.0) % 360.0
    exposed = sorted(
        (
            {
                **p,
                "distance_km": round(_haversine_km(center_lat, center_lon, p["lat"], p["lon"]), 2),
                "exposure_tier": (
                    "HIGH" if _haversine_km(center_lat, center_lon, p["lat"], p["lon"]) < 3.5
                    else "MODERATE" if _haversine_km(center_lat, center_lon, p["lat"], p["lon"]) < 7.0
                    else "LOW"
                ),
            }
            for p in places
        ),
        key=lambda d: d["distance_km"],
    )[:limit]
    return {
        "is_planning_estimate": True,
        "disclaimer": "PLANNING ESTIMATE ONLY — not authorised emergency evacuation instructions.",
        "source": "OpenStreetMap (cached nilgiris_places_raw.json)",
        "primary_upwind_egress_bearing_deg": round(safe_bearing_deg, 1),
        "alternative_flank_egress_bearing_deg": round(alt_bearing_deg, 1),
        "nearby_settlements": exposed,
    }


def simulate_firebreak_effectiveness(
    forest: VirtualForest,
    wx: WeatherPoint,
    ignitions: list[tuple[int, int]],
    fb_y: int,
    fb_x: int,
    vertical: bool = True,
    half: int = 6,
    steps: int = 20,
    seed: int = 42,
) -> dict[str, Any]:
    """Compare baseline spread vs. hypothetical firebreak under identical seed and weather."""
    base_eng = FireSimulationEngine(forest.clone(), seed=seed)
    base_eng.ignite(ignitions or [(32, 32)])
    base_last: dict[str, Any] = {}
    for _ in range(steps):
        base_last = base_eng.step(wx)

    fb_eng = FireSimulationEngine(forest.clone(), seed=seed)
    fb_eng.ignite(ignitions or [(32, 32)])
    cleared = fb_eng.clear_line(fb_y, fb_x, vertical=vertical, half=half)
    fb_last: dict[str, Any] = {}
    for _ in range(steps):
        fb_last = fb_eng.step(wx)

    base_ha = float(base_last.get("burned_ha", 0.0))
    fb_ha = float(fb_last.get("burned_ha", 0.0))
    saved_ha = round(base_ha - fb_ha, 2)
    pct = round((saved_ha / base_ha) * 100.0, 1) if base_ha > 0 else 0.0
    return {
        "steps": steps,
        "seed": seed,
        "firebreak_cells_cleared": cleared,
        "baseline_burned_ha": base_ha,
        "firebreak_burned_ha": fb_ha,
        "area_saved_ha": saved_ha,
        "reduction_pct": pct,
        "baseline_contained": bool(base_last.get("contained", False)),
        "firebreak_contained": bool(fb_last.get("contained", False)),
    }


def run_monte_carlo_ensemble(
    forest: VirtualForest,
    wx: WeatherPoint,
    ignitions: list[tuple[int, int]],
    n_runs: int = 8,
    steps: int = 18,
    base_seed: int = 100,
) -> dict[str, Any]:
    """Run N perturbed-weather simulations to quantify burned-area and perimeter uncertainty."""
    rng = np.random.default_rng(base_seed)
    n_runs = max(2, min(int(n_runs), 24))
    hit_counts = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
    burned_areas: list[float] = []

    for i in range(n_runs):
        eng = FireSimulationEngine(forest.clone(), seed=base_seed + i)
        eng.ignite(ignitions or [(32, 32)])
        p_wx = WeatherPoint(
            speed_ms=max(0.0, wx.speed_ms + float(rng.normal(0.0, 1.5))),
            to_deg=(wx.to_deg + float(rng.normal(0.0, 12.0))) % 360.0,
            temp_c=wx.temp_c + float(rng.normal(0.0, 1.0)),
            humidity_pct=float(np.clip(wx.humidity_pct + float(rng.normal(0.0, 3.0)), 5.0, 95.0)),
            moisture_offset_pct=wx.moisture_offset_pct + float(rng.normal(0.0, 2.0)),
        )
        last: dict[str, Any] = {}
        for _ in range(steps):
            last = eng.step(p_wx)
        aff = (eng.forest.fire_state == STATE_BURNING) | (eng.forest.fire_state == STATE_BURNED)
        hit_counts += aff.astype(np.float32)
        burned_areas.append(float(last.get("burned_ha", 0.0)))

    probs = hit_counts / float(n_runs)
    arr = np.asarray(burned_areas, dtype=np.float32)
    return {
        "n_runs": n_runs,
        "steps": steps,
        "base_seed": base_seed,
        "mean_burned_ha": round(float(arr.mean()), 2),
        "std_burned_ha": round(float(arr.std()), 2),
        "p10_burned_ha": round(float(np.percentile(arr, 10)), 2),
        "p90_burned_ha": round(float(np.percentile(arr, 90)), 2),
        "cells_gt_50pct_exposure": int((probs >= 0.5).sum()),
        "exposure_probability_grid": np.round(probs, 3).tolist(),
    }


def build_fireline_alert_payload(
    severity: str,
    location_name: str,
    latitude: float,
    longitude: float,
    affected_zone: str,
    message: str,
    incident_id: str | None = None,
) -> dict[str, Any]:
    """Build the 12-field FIRELINE ALERT payload clearly labelled as simulation."""
    clean_msg = message.strip()
    if "[DEMO / SIMULATION]" not in clean_msg.upper() and "[SIMULATION]" not in clean_msg.upper():
        clean_msg = f"[DEMO / SIMULATION] {clean_msg}"
    return {
        "alert_id": f"ALT-SIM-{uuid4().hex[:10].upper()}",
        "incident_id": incident_id or f"SIM-INC-{uuid4().hex[:8].upper()}",
        "source": "FIRELINE_AI_SIM",
        "simulation_mode": True,
        "severity": severity.upper(),
        "location_name": location_name,
        "latitude": round(float(latitude), 6),
        "longitude": round(float(longitude), 6),
        "affected_zone": affected_zone,
        "message": clean_msg,
        "detected_at": datetime.now(timezone.utc).isoformat(),
        "status": "ACTIVE",
    }


def emit_fireline_alert(payload: dict[str, Any], target_url: str | None = None) -> dict[str, Any]:
    """Optionally POST a simulation alert to a configured FIRELINE ALERT server URL."""
    base = (target_url or os.environ.get("FIRELINE_ALERT_URL") or "").strip().rstrip("/")
    if not base:
        return {
            "delivered": False,
            "reason": "No target_url or FIRELINE_ALERT_URL configured; returning payload preview only.",
            "payload": payload,
        }
    endpoint = f"{base}/api/alerts"
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return {"delivered": True, "endpoint": endpoint, "response": body, "payload": payload}
