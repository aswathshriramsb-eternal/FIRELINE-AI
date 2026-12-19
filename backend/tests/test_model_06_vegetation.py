"""Tests for MODEL 06 — Vegetation & Fuel Condition Prediction AI."""
from __future__ import annotations

import json

import numpy as np
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest
from backend.predictive.model_06_vegetation import (
    MODEL_06_EVAL_PATH,
    MODEL_06_RASTER_PATH,
    VegetationFuelPredictor,
    apply_scl_cloud_mask,
    compute_ndmi,
    compute_ndvi,
)


def test_spectral_cloud_mask_and_indices() -> None:
    red = np.array([[0.1, 0.2], [0.15, 0.3]], dtype=np.float32)
    nir = np.array([[0.5, 0.6], [0.45, 0.3]], dtype=np.float32)
    swir = np.array([[0.2, 0.3], [0.25, 0.4]], dtype=np.float32)
    scl = np.array([[4, 9], [4, 3]], dtype=np.int16)  # (0,1)=cloud_high, (1,1)=cloud_shadow

    red_m = apply_scl_cloud_mask(red, scl)
    nir_m = apply_scl_cloud_mask(nir, scl)
    swir_m = apply_scl_cloud_mask(swir, scl)
    ndvi = compute_ndvi(red_m, nir_m)
    ndmi = compute_ndmi(nir_m, swir_m)

    assert np.isfinite(ndvi[0, 0]) and np.isnan(ndvi[0, 1]) and np.isnan(ndvi[1, 1])
    assert abs(float(ndvi[0, 0]) - (0.5 - 0.1) / (0.5 + 0.1)) < 1e-5
    assert abs(float(ndmi[0, 0]) - (0.5 - 0.2) / (0.5 + 0.2)) < 1e-5


def test_fuel_condition_estimation_and_api() -> None:
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    pred = VegetationFuelPredictor()

    cool = pred.estimate(forest, WeatherPoint(4.0, 90.0, 16.0, 75.0))
    hot = pred.estimate(forest, WeatherPoint(10.0, 90.0, 35.0, 20.0), save_path=MODEL_06_RASTER_PATH)
    assert MODEL_06_RASTER_PATH.exists()
    assert hot["summary"]["mean_fuel_dryness"] > cool["summary"]["mean_fuel_dryness"]
    assert len(hot["maps"]["fuel_dryness_map"]) == 64
    assert len(hot["maps"]["fuel_classification_raster"]) == 64

    eval_rep = {
        "model_id": "MODEL_06_VEGETATION_FUEL_CONDITION",
        "cool_humid_summary": cool["summary"],
        "hot_dry_summary": hot["summary"],
        "sentinel2_status": hot["sentinel2_status"],
        "disclaimer": hot["disclaimer"],
    }
    MODEL_06_EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_06_EVAL_PATH.write_text(json.dumps(eval_rep, indent=2), encoding="utf-8")

    with TestClient(app) as client:
        r = client.get("/api/model06/fuel-condition")
        assert r.status_code == 200
        assert r.json()["model_id"] == "MODEL_06_VEGETATION_FUEL_CONDITION"
