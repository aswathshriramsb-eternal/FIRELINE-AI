"""MODEL 12 — Post-Fire Damage & Ecological Recovery AI.

Provides:
- Cloud-masked NBR, dNBR (Key & Benson 2006 / USGS), and delta-NDVI calculations when
  pre/post Sentinel-2 or Landsat scenes are supplied
- Simulation-derived post-fire burn severity, vegetation change, and exploratory
  ecological recovery trend maps on the 64x64 (100 m) grid when multi-temporal satellite
  pairs are unavailable offline

Explicitly states that exact ecosystem recovery cannot be predicted without multi-year
post-fire reference observations.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import CELL_AREA_HA, GRID_SIZE, OUTPUTS_DIR, ROOT_DIR, STATE_BURNED, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_06_vegetation import apply_scl_cloud_mask, compute_ndvi

MODEL_12_EVAL_PATH = OUTPUTS_DIR / "models" / "model_12_evaluation.json"
MODEL_12_SAMPLE_PATH = OUTPUTS_DIR / "models" / "model_12_postfire_sample.json"

# Relative ecological recovery speed index [0..1] by veg_type (1=grass fast, 4=dense shola slow)
VEG_RECOVERY_RATE = np.array([0.0, 0.90, 0.65, 0.40, 0.25, 0.50], dtype=np.float32)
VEG_LABELS = {1: "grassland", 2: "shrubland", 3: "mixed_forest", 4: "dense_forest", 5: "built_up_edge"}


def compute_nbr(nir: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """Normalized Burn Ratio = (NIR - SWIR2) / (NIR + SWIR2), NaN-safe."""
    denom = nir + swir2
    valid = np.isfinite(nir) & np.isfinite(swir2) & (np.abs(denom) > 1e-6)
    out = np.full(nir.shape, np.nan, dtype=np.float32)
    out[valid] = np.clip((nir[valid] - swir2[valid]) / denom[valid], -1.0, 1.0)
    return out


def classify_usgs_dnbr(dnbr: float) -> str:
    """USGS Key & Benson (2006) dNBR burn severity thresholds."""
    if not np.isfinite(dnbr):
        return "NO_DATA"
    if dnbr >= 0.66:
        return "HIGH_SEVERITY"
    if dnbr >= 0.44:
        return "MODERATE_HIGH"
    if dnbr >= 0.27:
        return "MODERATE_LOW"
    if dnbr >= 0.10:
        return "LOW_SEVERITY"
    return "UNBURNED"


class PostFireRecoveryAssessor:
    """Estimates post-fire burn severity, vegetation loss, and exploratory recovery trends."""

    def assess(
        self,
        forest: VirtualForest,
        pre_post_npz: Path | str | None = None,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        s2_pair = Path(pre_post_npz) if pre_post_npz else ROOT_DIR / "data" / "raw" / "nilgiris" / "sentinel2_pre_post.npz"
        has_pair = s2_pair.exists()

        burned_or_burning = (forest.fire_state == STATE_BURNED) | (forest.fire_state == STATE_BURNING)
        fuel_consumed_frac = np.where(
            forest.base_fuel > 0.0,
            np.clip(1.0 - forest.fuel_availability / np.maximum(forest.base_fuel, 1e-5), 0.0, 1.0),
            0.0,
        ).astype(np.float32)

        if has_pair:
            d = np.load(s2_pair)
            pre_nir = apply_scl_cloud_mask(d["pre_nir"], d["pre_scl"])
            pre_red = apply_scl_cloud_mask(d["pre_red"], d["pre_scl"])
            pre_swir2 = apply_scl_cloud_mask(d["pre_swir2"], d["pre_scl"])
            post_nir = apply_scl_cloud_mask(d["post_nir"], d["post_scl"])
            post_red = apply_scl_cloud_mask(d["post_red"], d["post_scl"])
            post_swir2 = apply_scl_cloud_mask(d["post_swir2"], d["post_scl"])

            ndvi_pre = compute_ndvi(pre_red, pre_nir)
            ndvi_post = compute_ndvi(post_red, post_nir)
            nbr_pre = compute_nbr(pre_nir, pre_swir2)
            nbr_post = compute_nbr(post_nir, post_swir2)
            dnbr = (nbr_pre - nbr_post).astype(np.float32)
            delta_ndvi = (ndvi_post - ndvi_pre).astype(np.float32)
            data_quality = "satellite_pre_post_nbr"
            base_uncert = 0.20
        else:
            # Simulation-derived dNBR & delta-NDVI proxy (explicitly flagged)
            dnbr = np.where(
                burned_or_burning,
                np.clip(0.18 + 0.62 * fuel_consumed_frac * (0.5 + 0.5 * forest.vegetation_density), 0.0, 0.90),
                0.0,
            ).astype(np.float32)
            delta_ndvi = (-0.55 * dnbr).astype(np.float32)
            data_quality = "simulation_fuel_loss_proxy (no pre/post Sentinel-2 pair)"
            base_uncert = 0.45

        sev_counts = {"UNBURNED": 0, "LOW_SEVERITY": 0, "MODERATE_LOW": 0, "MODERATE_HIGH": 0, "HIGH_SEVERITY": 0, "NO_DATA": 0}
        sev_grid: list[list[str]] = []
        for r in range(GRID_SIZE):
            row_s: list[str] = []
            for c in range(GRID_SIZE):
                cls = classify_usgs_dnbr(float(dnbr[r, c]))
                sev_counts[cls] += 1
                row_s.append(cls)
            sev_grid.append(row_s)

        # Exploratory recovery trend index [0..1] for affected cells (higher = faster potential recovery)
        vt = np.clip(forest.veg_type, 0, 5)
        moist_support = np.clip(forest.moisture / 30.0, 0.2, 1.0)
        sev_penalty = np.clip(1.0 - 0.65 * np.nan_to_num(dnbr, nan=0.5), 0.2, 1.0)
        recovery_trend = np.where(
            burned_or_burning | (np.nan_to_num(dnbr, nan=0.0) >= 0.10),
            np.clip(VEG_RECOVERY_RATE[vt] * moist_support * sev_penalty, 0.05, 1.0),
            1.0,
        ).astype(np.float32)

        eco_zones: dict[str, Any] = {}
        for code, label in VEG_LABELS.items():
            m = forest.veg_type == code
            aff_m = m & (burned_or_burning | (np.nan_to_num(dnbr, nan=0.0) >= 0.10))
            eco_zones[label] = {
                "total_ha": round(int(m.sum()) * CELL_AREA_HA, 1),
                "affected_ha": round(int(aff_m.sum()) * CELL_AREA_HA, 1),
                "mean_dnbr_affected": round(float(np.nanmean(dnbr[aff_m])) if aff_m.any() else 0.0, 3),
                "mean_recovery_trend": round(float(recovery_trend[aff_m].mean()) if aff_m.any() else 1.0, 3),
            }

        out = {
            "model_id": "MODEL_12_POSTFIRE_DAMAGE_RECOVERY",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "data_quality": data_quality,
            "uncertainty_score": base_uncert,
            "disclaimer": "EXPLORATORY POST-FIRE & RECOVERY ESTIMATE — exact ecosystem recovery cannot be predicted without multi-year field/satellite observations.",
            "summary": {
                "affected_area_ha": round(int((burned_or_burning | (np.nan_to_num(dnbr, nan=0.0) >= 0.10)).sum()) * CELL_AREA_HA, 2),
                "mean_dnbr_affected": round(float(np.nanmean(dnbr[burned_or_burning])) if burned_or_burning.any() else 0.0, 3),
                "mean_delta_ndvi_affected": round(float(np.nanmean(delta_ndvi[burned_or_burning])) if burned_or_burning.any() else 0.0, 3),
                "severity_distribution": sev_counts,
            },
            "ecological_zones": eco_zones,
            "maps": {
                "burn_severity_map": sev_grid,
                "dnbr_map": np.round(np.nan_to_num(dnbr, nan=0.0), 3).tolist(),
                "vegetation_change_map": np.round(np.nan_to_num(delta_ndvi, nan=0.0), 3).tolist(),
                "recovery_trend_map": np.round(recovery_trend, 3).tolist(),
            },
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out


def run_model_12_validation(save_path: Path | str | None = MODEL_12_EVAL_PATH) -> dict[str, Any]:
    """Validate post-fire burn severity and ecological recovery assessment on Nilgiris simulation."""
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(9.0, 75.0, 32.0, 26.0, -5.0)
    eng.ignite([(26, 26)])
    for _ in range(8):
        eng.step(wx)

    res = PostFireRecoveryAssessor().assess(eng.forest, save_path=MODEL_12_SAMPLE_PATH)
    rep = {
        "model_id": "MODEL_12_POSTFIRE_DAMAGE_RECOVERY",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_quality": res["data_quality"],
        "summary": res["summary"],
        "ecological_zones": res["ecological_zones"],
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep
