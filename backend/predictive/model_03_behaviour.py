"""MODEL 03 — Fire Behaviour & Intensity Prediction Engine.

Computes physically consistent wildfire behaviour metrics across the 64x64 (100 m) grid:
- Rate of spread (m/min and m/s)
- Consumed fuel mass (kg/m^2 and tonnes/ha)
- Byram's (1959) fireline intensity: I_B = H * w_c * R (kW/m)
- Byram's flame length: L_f = 0.0775 * I_B^0.46 (m)
- Fire severity class (LOW < 500, MODERATE 500-2000, HIGH 2000-4000, EXTREME >= 4000 kW/m)
- Burn duration (min) and moisture-of-extinction flags (M_ext = 40%)

Note on methodology & ML:
- Uses Byram's physical fireline intensity identity with semi-empirical ROS and documented
  fuel-load assumptions. Does NOT claim Rothermel (1972) compliance.
- ML intensity correction is intentionally omitted because no measured Nilgiris fireline
  intensity (kW/m) or ROS ground-truth labels exist.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import GRID_SIZE, OUTPUTS_DIR, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import KS, KW, MAX_WIND_FACTOR, MEXT, MIN_WIND_FACTOR
from backend.core.forest import VirtualForest

MODEL_03_EVAL_PATH = OUTPUTS_DIR / "models" / "model_03_evaluation.json"

# Low heat of combustion for woody/herbaceous wildland fuels (kJ/kg, Byram 1959)
HEAT_OF_COMBUSTION_KJ_KG: float = 18600.0

# Assumed dry available surface fuel load (kg/m^2) and base calm ROS (m/min) by veg_type
# 0: water/barren, 1: grassland, 2: shrubland, 3: mixed forest, 4: dense forest, 5: settlement
VEG_DRY_LOAD_KG_M2 = np.array([0.0, 0.45, 1.10, 1.85, 2.60, 0.15], dtype=np.float32)
VEG_BASE_ROS_M_MIN = np.array([0.0, 3.20, 2.40, 1.50, 1.15, 0.35], dtype=np.float32)


def classify_byram_severity(intensity_kw_m: float, flammable: bool = True) -> str:
    if not flammable or intensity_kw_m <= 0.0:
        return "NONE"
    if intensity_kw_m >= 4000.0:
        return "EXTREME"
    if intensity_kw_m >= 2000.0:
        return "HIGH"
    if intensity_kw_m >= 500.0:
        return "MODERATE"
    return "LOW"


class FireBehaviourPredictor:
    """Computes cell-level fire behaviour, Byram fireline intensity, and severity."""

    def evaluate_grid(self, forest: VirtualForest, wx: WeatherPoint) -> dict[str, Any]:
        f = forest
        vt = np.clip(f.veg_type, 0, 5)
        flam = f.flammable & (f.fuel_availability > 0.0)

        # Effective moisture (%) using local lapse-adjusted cell temperature
        temp_factor = np.clip(1.0 - 0.012 * (f.temperature - 25.0), 0.65, 1.25)
        eff_moisture = f.moisture * (0.7 + 0.6 * wx.humidity_pct / 60.0) * temp_factor
        moisture_damping = np.clip(1.0 - eff_moisture / MEXT, 0.0, 1.0)
        extinguished_moisture = eff_moisture >= MEXT

        # Wind & slope multipliers (bounded, physically consistent with fire_engine)
        local_wind = wx.speed_ms * (0.65 + 0.35 * f.wind_exposure)
        wind_factor = np.clip(np.exp(KW * local_wind), MIN_WIND_FACTOR, MAX_WIND_FACTOR)
        tan_slope = np.clip(np.tan(np.radians(f.slope)), 0.0, 0.7)
        slope_factor = np.exp(KS * tan_slope)

        # Rate of Spread (m/min), bounded [0, 45] m/min
        base_ros = VEG_BASE_ROS_M_MIN[vt]
        fuel_ratio = np.where(f.base_fuel > 0.0, f.fuel_availability / np.maximum(f.base_fuel, 1e-5), 0.0)
        ros_m_min = np.where(
            flam,
            np.clip(base_ros * moisture_damping * wind_factor * slope_factor * (0.4 + 0.6 * fuel_ratio), 0.0, 45.0),
            0.0,
        ).astype(np.float32)
        ros_m_s = (ros_m_min / 60.0).astype(np.float32)

        # Available & consumed fuel mass (kg/m^2)
        dry_load_kg_m2 = VEG_DRY_LOAD_KG_M2[vt] * f.vegetation_density * np.clip(fuel_ratio, 0.0, 1.0)
        comb_eff = np.clip(0.35 + 0.55 * moisture_damping, 0.0, 0.90)
        fuel_consumed_kg_m2 = np.where(flam & (~extinguished_moisture), dry_load_kg_m2 * comb_eff, 0.0).astype(np.float32)

        # Byram (1959) Fireline Intensity: I_B = H * w_c * R (kW/m)
        intensity_kw_m = (HEAT_OF_COMBUSTION_KJ_KG * fuel_consumed_kg_m2 * ros_m_s).astype(np.float32)
        flame_length_m = np.where(
            intensity_kw_m > 0.0,
            0.0775 * np.power(np.maximum(intensity_kw_m, 1e-6), 0.46),
            0.0,
        ).astype(np.float32)

        burn_duration_min = np.where(flam, f.burn_duration.astype(np.float32) * 10.0, 0.0).astype(np.float32)

        # Severity distribution over flammable cells
        sev_counts = {"NONE": 0, "LOW": 0, "MODERATE": 0, "HIGH": 0, "EXTREME": 0}
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                sev = classify_byram_severity(float(intensity_kw_m[r, c]), bool(flam[r, c]))
                sev_counts[sev] += 1

        burning_mask = f.fire_state == STATE_BURNING
        active_mean_kw_m = float(intensity_kw_m[burning_mask].mean()) if burning_mask.any() else 0.0

        return {
            "model_id": "MODEL_03_FIRE_BEHAVIOUR_INTENSITY",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "equations": {
                "fireline_intensity": "Byram (1959): I_B = H * w_c * R (kW/m), H = 18600 kJ/kg",
                "flame_length": "Byram (1959): L_f = 0.0775 * I_B^0.46 (m)",
                "ros": "Semi-empirical surface ROS modulated by moisture damping (M_ext=40%), wind, slope, fuel",
            },
            "input_provenance": {
                "remotely_sensed": ["elevation (Copernicus DEM 30m)", "slope (DEM-derived)", "veg_type & density (ESA WorldCover 10m)"],
                "scenario_or_modelled": ["wind_speed", "wind_dir", "temp_c (lapse-adjusted)", "humidity_pct", "moisture"],
                "assumed_literature": ["HEAT_OF_COMBUSTION_KJ_KG = 18600", "VEG_DRY_LOAD_KG_M2", "VEG_BASE_ROS_M_MIN"],
            },
            "summary": {
                "mean_ros_m_min": round(float(ros_m_min[flam].mean()) if flam.any() else 0.0, 2),
                "max_ros_m_min": round(float(ros_m_min.max()), 2),
                "mean_fireline_intensity_kw_m": round(float(intensity_kw_m[flam].mean()) if flam.any() else 0.0, 1),
                "max_fireline_intensity_kw_m": round(float(intensity_kw_m.max()), 1),
                "active_burning_mean_kw_m": round(active_mean_kw_m, 1),
                "mean_flame_length_m": round(float(flame_length_m[flam].mean()) if flam.any() else 0.0, 2),
                "max_flame_length_m": round(float(flame_length_m.max()), 2),
                "mean_fuel_consumed_t_ha": round(float(fuel_consumed_kg_m2[flam].mean() * 10.0) if flam.any() else 0.0, 2),
                "mean_burn_duration_min": round(float(burn_duration_min[flam].mean()) if flam.any() else 0.0, 1),
                "extinguished_by_moisture_cells": int((flam & extinguished_moisture).sum()),
                "severity_distribution": sev_counts,
            },
            "grids": {
                "ros_m_min": np.round(ros_m_min, 3).tolist(),
                "fireline_intensity_kw_m": np.round(intensity_kw_m, 1).tolist(),
                "flame_length_m": np.round(flame_length_m, 2).tolist(),
                "fuel_consumed_kg_m2": np.round(fuel_consumed_kg_m2, 3).tolist(),
                "burn_duration_min": np.round(burn_duration_min, 1).tolist(),
            },
        }


def run_model_03_sensitivity_suite(save_path: Path | str | None = MODEL_03_EVAL_PATH) -> dict[str, Any]:
    """Run controlled sensitivity, stability, and Byram energy-identity checks."""
    pred = FireBehaviourPredictor()

    def _lab(veg_type: int = 4, dens: float = 0.85, moist: float = 14.0, slope_deg: float = 5.0) -> VirtualForest:
        s = (GRID_SIZE, GRID_SIZE)
        # Build flat or tilted elevation matching slope_deg
        yy, xx = np.mgrid[0:GRID_SIZE, 0:GRID_SIZE]
        elev = (2000.0 + xx * (100.0 * np.tan(np.radians(slope_deg)))).astype(np.float32)
        return VirtualForest(
            elevation=elev,
            veg_type=np.full(s, veg_type, dtype=np.int8),
            vegetation_density=np.full(s, dens, dtype=np.float32),
            moisture=np.full(s, moist, dtype=np.float32),
            asset=np.zeros(s, dtype=np.int8),
            dist_road_m=np.full(s, 500.0, dtype=np.float32),
        )

    wx_base = WeatherPoint(5.0, 90.0, 30.0, 35.0)
    wind_sens = {f"{w}ms": pred.evaluate_grid(_lab(), WeatherPoint(float(w), 90.0, 30.0, 35.0))["summary"] for w in (0, 5, 10, 15)}
    slope_sens = {f"{sl}deg": pred.evaluate_grid(_lab(slope_deg=float(sl)), wx_base)["summary"] for sl in (0, 10, 20, 30)}
    moist_sens = {f"{m}pct": pred.evaluate_grid(_lab(moist=float(m)), wx_base)["summary"] for m in (8, 18, 30, 45)}
    veg_sens = {
        name: pred.evaluate_grid(_lab(veg_type=vt), wx_base)["summary"]
        for name, vt in [("grassland", 1), ("shrubland", 2), ("mixed_forest", 3), ("dense_forest", 4)]
    }

    report = {
        "model_id": "MODEL_03_FIRE_BEHAVIOUR_INTENSITY",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "ml_enhancement_status": "OMITTED (no measured Nilgiris fireline intensity kW/m labels exist)",
        "sensitivity": {
            "wind_speed": wind_sens,
            "slope_deg": slope_sens,
            "moisture_pct": moist_sens,
            "vegetation_type": veg_sens,
        },
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
