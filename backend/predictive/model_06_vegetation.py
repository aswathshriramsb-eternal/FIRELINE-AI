"""MODEL 06 — Vegetation & Fuel Condition Prediction AI.

Provides:
- Sentinel-2 / Landsat spectral preprocessing primitives (SCL cloud masking, NDVI, NDMI, missing-data handling)
- Reproducible offline fuel condition estimation from cached ESA WorldCover 2021 (10 m),
  Copernicus DEM (30 m), and Open-Meteo / WeatherPoint meteorological conditions
- 64x64 (100 m) rasters: vegetation_condition_map, fuel_availability_map,
  fuel_dryness_map, fuel_classification_raster, and data_quality_uncertainty_map.

Note: No field-sampled Live Fuel Moisture Content (LFMC) labels exist in the Nilgiris dataset,
so a transparent index-based estimation system is used (no fabricated ML moisture labels).
NDVI/NDMI alone are never claimed to directly measure combustible fuel moisture.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import GRID_SIZE, OUTPUTS_DIR, ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest

MODEL_06_EVAL_PATH = OUTPUTS_DIR / "models" / "model_06_evaluation.json"
MODEL_06_RASTER_PATH = OUTPUTS_DIR / "models" / "model_06_fuel_condition.json"

FUEL_CLASS_LABELS: dict[int, str] = {
    0: "non_flammable",
    1: "light_grass_crop",
    2: "shrub_fuel",
    3: "mixed_forest_fuel",
    4: "dense_timber_litter",
    5: "urban_interface_fuel",
}

# Sentinel-2 Scene Classification Layer (SCL) classes to mask:
# 0=no_data, 1=saturated/defective, 3=cloud_shadow, 8=cloud_med, 9=cloud_high, 10=thin_cirrus, 11=snow
S2_MASKED_SCL_CLASSES = (0, 1, 3, 8, 9, 10, 11)


def apply_scl_cloud_mask(band: np.ndarray, scl: np.ndarray) -> np.ndarray:
    """Mask cloud, shadow, and invalid SCL pixels as NaN."""
    invalid = np.isin(scl, S2_MASKED_SCL_CLASSES) | ~np.isfinite(band)
    return np.where(invalid, np.nan, band.astype(np.float32)).astype(np.float32)


def compute_ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Normalized Difference Vegetation Index = (NIR - Red) / (NIR + Red), NaN-safe."""
    denom = nir + red
    valid = np.isfinite(red) & np.isfinite(nir) & (np.abs(denom) > 1e-6)
    out = np.full(red.shape, np.nan, dtype=np.float32)
    out[valid] = np.clip((nir[valid] - red[valid]) / denom[valid], -1.0, 1.0)
    return out


def compute_ndmi(nir: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """Normalized Difference Moisture Index = (NIR - SWIR) / (NIR + SWIR), NaN-safe."""
    denom = nir + swir
    valid = np.isfinite(nir) & np.isfinite(swir) & (np.abs(denom) > 1e-6)
    out = np.full(nir.shape, np.nan, dtype=np.float32)
    out[valid] = np.clip((nir[valid] - swir[valid]) / denom[valid], -1.0, 1.0)
    return out


class VegetationFuelPredictor:
    """Estimates 64x64 vegetation condition, fuel availability, dryness, and uncertainty."""

    def estimate(
        self,
        forest: VirtualForest,
        wx: WeatherPoint,
        sentinel2_npz: Path | str | None = None,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        s2_path = Path(sentinel2_npz) if sentinel2_npz else ROOT_DIR / "data" / "raw" / "nilgiris" / "sentinel2_bands.npz"
        has_s2 = s2_path.exists()

        veg_dens = np.clip(forest.vegetation_density, 0.0, 1.0).astype(np.float32)
        fuel_avail = np.clip(forest.fuel_availability, 0.0, 1.0).astype(np.float32)
        veg_class = np.clip(forest.veg_type, 0, 5).astype(np.int8)

        # Weather-driven Vapour Pressure Deficit (VPD) proxy + cell moisture dryness
        temp_c = forest.temperature
        es_kpa = 0.6108 * np.exp((17.27 * temp_c) / (temp_c + 237.3))
        vpd_kpa = es_kpa * np.clip(1.0 - wx.humidity_pct / 100.0, 0.0, 1.0)
        vpd_norm = np.clip(vpd_kpa / 3.5, 0.0, 1.0)
        moist_dry = np.clip(1.0 - forest.moisture / 40.0, 0.0, 1.0)

        ndvi_mean: float | None = None
        ndmi_mean: float | None = None
        cloud_masked_pct = 100.0

        if has_s2:
            s2 = np.load(s2_path)
            red = apply_scl_cloud_mask(s2["red"], s2["scl"])
            nir = apply_scl_cloud_mask(s2["nir"], s2["scl"])
            swir = apply_scl_cloud_mask(s2["swir"], s2["scl"])
            ndvi = compute_ndvi(red, nir)
            ndmi = compute_ndmi(nir, swir)
            valid_mask = np.isfinite(ndvi) & np.isfinite(ndmi)
            cloud_masked_pct = round(100.0 * (1.0 - float(valid_mask.mean())), 1)
            ndvi_mean = round(float(np.nanmean(ndvi)), 3) if valid_mask.any() else None
            ndmi_mean = round(float(np.nanmean(ndmi)), 3) if valid_mask.any() else None
            ndvi_fill = np.where(np.isfinite(ndvi), np.clip((ndvi + 0.1) / 0.9, 0.0, 1.0), veg_dens)
            ndmi_dry = np.where(np.isfinite(ndmi), np.clip(1.0 - (ndmi + 0.2) / 0.8, 0.0, 1.0), moist_dry)
            veg_cond = (0.5 * veg_dens + 0.5 * ndvi_fill).astype(np.float32)
            dryness = np.clip(0.45 * moist_dry + 0.30 * vpd_norm + 0.25 * ndmi_dry, 0.0, 1.0).astype(np.float32)
            base_uncert = 0.18
        else:
            veg_cond = veg_dens.copy()
            dryness = np.clip(0.60 * moist_dry + 0.40 * vpd_norm, 0.0, 1.0).astype(np.float32)
            base_uncert = 0.38

        dryness = np.where(forest.flammable, dryness, 0.0).astype(np.float32)
        uncert = np.where(forest.flammable, base_uncert + 0.12 * (1.0 - veg_dens), 0.10).astype(np.float32)
        uncert = np.clip(uncert, 0.0, 1.0).astype(np.float32)

        class_counts = {label: int((veg_class == code).sum()) for code, label in FUEL_CLASS_LABELS.items()}

        out = {
            "model_id": "MODEL_06_VEGETATION_FUEL_CONDITION",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "estimation_method": (
                "Sentinel-2 NDVI/NDMI + WorldCover + VPD index"
                if has_s2
                else "Transparent index-based estimation (ESA WorldCover 2021 10m + VPD/moisture proxy; no live Sentinel-2 scene)"
            ),
            "ml_training_status": "OMITTED (no field-sampled Live Fuel Moisture Content ground-truth labels)",
            "disclaimer": "NDVI/NDMI and VPD are relative dryness indicators, not direct measurements of combustible fuel moisture.",
            "sentinel2_status": {
                "local_scene_present": has_s2,
                "cloud_masked_pct": cloud_masked_pct,
                "mean_ndvi": ndvi_mean,
                "mean_ndmi": ndmi_mean,
            },
            "summary": {
                "mean_vegetation_condition": round(float(veg_cond[forest.flammable].mean()) if forest.flammable.any() else 0.0, 3),
                "mean_fuel_availability": round(float(fuel_avail[forest.flammable].mean()) if forest.flammable.any() else 0.0, 3),
                "mean_fuel_dryness": round(float(dryness[forest.flammable].mean()) if forest.flammable.any() else 0.0, 3),
                "high_dryness_cells_gt_0_6": int(((dryness >= 0.6) & forest.flammable).sum()),
                "mean_uncertainty": round(float(uncert.mean()), 3),
                "fuel_class_counts": class_counts,
            },
            "maps": {
                "vegetation_condition_map": np.round(veg_cond, 3).tolist(),
                "fuel_availability_map": np.round(fuel_avail, 3).tolist(),
                "fuel_dryness_map": np.round(dryness, 3).tolist(),
                "fuel_classification_raster": veg_class.tolist(),
                "data_quality_uncertainty_map": np.round(uncert, 3).tolist(),
            },
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out
