"""MODEL 07 — Smoke Dispersion & Air Quality Prediction AI.

Implements and compares:
1. Wind-driven advection baseline (downwind sector transport)
2. Simplified terrain-aware Gaussian plume approximation (lateral Pasquill-like sigma_y
   dispersion + ridge-elevation attenuation)

Explicitly documents missing atmospheric variables (PBLH, vertical wind shear, solar
insolation, PM2.5 emission factors, ground AQI monitors) and never claims precise
public-health exposure predictions.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import CELL_AREA_HA, CELL_SIZE_M, GRID_SIZE, OUTPUTS_DIR, ROOT_DIR, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_04_impact import _load_cached_osm_assets

MODEL_07_EVAL_PATH = OUTPUTS_DIR / "models" / "model_07_evaluation.json"
MODEL_07_SAMPLE_PATH = OUTPUTS_DIR / "models" / "model_07_smoke_sample.json"


def _stability_proxy(wind_ms: float, temp_c: float) -> tuple[str, float]:
    """Simplified daytime/thermal stability class proxy (B=unstable, C=slightly unstable, D=neutral)."""
    if wind_ms < 2.5 and temp_c >= 26.0:
        return "B_unstable_proxy", 0.16
    if wind_ms < 6.0:
        return "C_moderate_proxy", 0.11
    return "D_neutral_proxy", 0.08


def _load_cached_baseline_aqi() -> dict[str, Any] | None:
    aqi_p = ROOT_DIR / "data" / "raw" / "nilgiris" / "open_meteo_aqi_ooty_coonoor.json"
    if not aqi_p.exists():
        return None
    try:
        raw = json.loads(aqi_p.read_text(encoding="utf-8"))
        cur = raw.get("current", {})
        return {
            "source": raw.get("source", "Open-Meteo Air Quality API"),
            "fetched_at_utc": raw.get("fetched_at_utc"),
            "observed_time_local": cur.get("time"),
            "pm2_5_ug_m3": cur.get("pm2_5"),
            "pm10_ug_m3": cur.get("pm10"),
            "us_aqi": cur.get("us_aqi"),
            "european_aqi": cur.get("european_aqi"),
            "boundary_layer_height_m": raw.get("boundary_layer_height_m"),
        }
    except Exception:
        return None


class SmokeDispersionPredictor:
    """Computes time-dependent smoke plume dispersion estimates and exposed mapped places."""

    def predict(
        self,
        forest: VirtualForest,
        wx: WeatherPoint,
        horizon_min: int = 30,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        baseline_aqi = _load_cached_baseline_aqi()
        burning = forest.fire_state == STATE_BURNING
        if not burning.any():
            zeros = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
            return {
                "model_id": "MODEL_07_SMOKE_DISPERSION",
                "is_estimate": True,
                "is_measured_aqi": bool(baseline_aqi),
                "baseline_air_quality": baseline_aqi,
                "disclaimer": "SIMPLIFIED SMOKE DISPERSION ESTIMATE — not a validated atmospheric chemistry or public-health air-quality model.",
                "horizon_min": int(horizon_min),
                "active_fire_sources": 0,
                "smoke_movement_direction_deg": round(float(wx.to_deg), 1),
                "exposed_area_ha": 0.0,
                "exposed_mapped_areas": [],
                "relative_concentration_grid": zeros.tolist(),
                "advection_baseline_grid": zeros.tolist(),
                "uncertainty_grid": zeros.tolist(),
            }

        by, bx = np.where(burning)
        intens = forest.fire_intensity[burning]
        elev = forest.elevation
        theta = math.radians(wx.to_deg)
        ex, ny = math.sin(theta), math.cos(theta)  # east, north unit vector
        yy, xx = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]

        stab_label, sigma_slope = _stability_proxy(wx.speed_ms, wx.temp_c)
        max_reach_m = max(400.0, wx.speed_ms * float(horizon_min) * 60.0 * 0.45)

        gauss_plume = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
        adv_plume = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

        for sy, sx, q in zip(by, bx, intens):
            dx_m = (xx - sx) * float(CELL_SIZE_M)
            dy_m = (sy - yy) * float(CELL_SIZE_M)  # positive northward
            along_m = dx_m * ex + dy_m * ny
            cross_m = -dx_m * ny + dy_m * ex

            # Terrain ridge attenuation (smoke partially blocked/diluted over much higher ridges)
            dz_m = np.maximum(0.0, elev - float(elev[sy, sx]))
            terrain_atten = np.exp(-dz_m / 450.0)

            in_reach = (along_m >= 0.0) & (along_m <= max_reach_m)
            # 1. Pure advection cone baseline
            cone_mask = in_reach & (np.abs(cross_m) <= 150.0 + 0.12 * along_m)
            adv_plume += np.where(cone_mask, float(q) * np.exp(-along_m / max(400.0, max_reach_m * 0.7)), 0.0)

            # 2. Simplified Gaussian plume approximation
            sigma_y = 95.0 + sigma_slope * np.maximum(along_m, 0.0)
            decay = np.exp(-np.maximum(along_m, 0.0) / max(500.0, max_reach_m * 0.65))
            lat_gauss = np.exp(-(cross_m ** 2) / (2.0 * (sigma_y ** 2)))
            gauss_plume += np.where(in_reach, float(q) * decay * lat_gauss * terrain_atten, 0.0)

        g_max = float(gauss_plume.max())
        if g_max > 0:
            gauss_plume = np.clip(gauss_plume / max(g_max, 1.0), 0.0, 1.0).astype(np.float32)
        a_max = float(adv_plume.max())
        if a_max > 0:
            adv_plume = np.clip(adv_plume / max(a_max, 1.0), 0.0, 1.0).astype(np.float32)

        # Uncertainty grows with downwind distance from nearest burning source and terrain slope
        cy, cx = float(by.mean()), float(bx.mean())
        dist_from_src_km = np.hypot((xx - cx) * 0.1, (yy - cy) * 0.1)
        uncert = np.where(
            gauss_plume > 0.02,
            np.clip(0.28 + 0.08 * dist_from_src_km + 0.12 * np.clip(forest.slope / 30.0, 0.0, 1.0), 0.0, 1.0),
            0.0,
        ).astype(np.float32)

        exposed_mask = gauss_plume >= 0.10
        exposed_places: list[dict[str, Any]] = []
        for a in _load_cached_osm_assets():
            conc = float(gauss_plume[a.row, a.col])
            if conc >= 0.08:
                exposed_places.append({
                    "asset_id": a.asset_id,
                    "name": a.name,
                    "category": a.category,
                    "source": a.source,
                    "row": a.row,
                    "col": a.col,
                    "relative_smoke_concentration": round(conc, 3),
                    "uncertainty": round(float(uncert[a.row, a.col]), 3),
                })
        exposed_places.sort(key=lambda d: d["relative_smoke_concentration"], reverse=True)

        missing_inputs = [
            "Upper-air vertical wind shear / radiosonde profiles",
            "Pasquill-Gifford solar insolation & cloud cover",
            "In-forest CPCB physical ground AQI probes",
        ]
        if not baseline_aqi or baseline_aqi.get("boundary_layer_height_m") is None:
            missing_inputs.insert(0, "Planetary Boundary Layer Height (PBLH)")
        if not baseline_aqi:
            missing_inputs.append("Regional baseline PM2.5 / AQI")

        out = {
            "model_id": "MODEL_07_SMOKE_DISPERSION",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "is_estimate": True,
            "is_measured_aqi": bool(baseline_aqi),
            "baseline_air_quality": baseline_aqi,
            "disclaimer": "SIMPLIFIED SMOKE DISPERSION ESTIMATE — not a validated atmospheric chemistry or public-health air-quality model.",
            "missing_atmospheric_inputs": missing_inputs,
            "horizon_min": int(horizon_min),
            "stability_proxy": stab_label,
            "active_fire_sources": int(len(by)),
            "smoke_movement_direction_deg": round(float(wx.to_deg), 1),
            "wind_speed_ms": round(float(wx.speed_ms), 2),
            "exposed_area_ha": round(int(exposed_mask.sum()) * CELL_AREA_HA, 2),
            "advection_baseline_area_ha": round(int((adv_plume >= 0.10).sum()) * CELL_AREA_HA, 2),
            "max_relative_concentration": round(float(gauss_plume.max()), 3),
            "exposed_mapped_areas": exposed_places[:15],
            "relative_concentration_grid": np.round(gauss_plume, 3).tolist(),
            "advection_baseline_grid": np.round(adv_plume, 3).tolist(),
            "uncertainty_grid": np.round(uncert, 3).tolist(),
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out


def run_model_07_validation(save_path: Path | str | None = MODEL_07_EVAL_PATH) -> dict[str, Any]:
    """Run benchmark symmetry, wind-direction, and horizon scaling validation."""
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx_east = WeatherPoint(8.0, 90.0, 31.0, 30.0)
    eng.ignite([(32, 20)])
    for _ in range(3):
        eng.step(wx_east)

    pred = SmokeDispersionPredictor()
    res_30 = pred.predict(eng.forest, wx_east, horizon_min=30, save_path=MODEL_07_SAMPLE_PATH)
    res_60 = pred.predict(eng.forest, wx_east, horizon_min=60)
    res_north = pred.predict(eng.forest, WeatherPoint(8.0, 0.0, 31.0, 30.0), horizon_min=30)

    report = {
        "model_id": "MODEL_07_SMOKE_DISPERSION",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "east_30min": {
            "exposed_area_ha": res_30["exposed_area_ha"],
            "advection_baseline_area_ha": res_30["advection_baseline_area_ha"],
            "stability_proxy": res_30["stability_proxy"],
        },
        "east_60min": {
            "exposed_area_ha": res_60["exposed_area_ha"],
            "advection_baseline_area_ha": res_60["advection_baseline_area_ha"],
        },
        "north_30min": {
            "exposed_area_ha": res_north["exposed_area_ha"],
            "direction_deg": res_north["smoke_movement_direction_deg"],
        },
        "missing_atmospheric_inputs": res_30["missing_atmospheric_inputs"],
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
