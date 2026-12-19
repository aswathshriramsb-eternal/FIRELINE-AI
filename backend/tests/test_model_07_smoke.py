"""Validation and API tests for MODEL 07 — Smoke Dispersion & Air Quality Prediction AI."""
from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import GRID_SIZE, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest
from backend.predictive.model_07_smoke import (
    MODEL_07_EVAL_PATH,
    MODEL_07_SAMPLE_PATH,
    SmokeDispersionPredictor,
    run_model_07_validation,
)


def test_gaussian_plume_symmetry_and_downwind_transport() -> None:
    s = (GRID_SIZE, GRID_SIZE)
    forest = VirtualForest(
        elevation=np.full(s, 2000.0, dtype=np.float32),
        veg_type=np.full(s, 4, dtype=np.int8),
        vegetation_density=np.full(s, 0.8, dtype=np.float32),
        moisture=np.full(s, 15.0, dtype=np.float32),
        asset=np.zeros(s, dtype=np.int8),
        dist_road_m=np.full(s, 500.0, dtype=np.float32),
    )
    forest.fire_state[32, 20] = STATE_BURNING
    forest.fire_intensity[32, 20] = 0.9

    pred = SmokeDispersionPredictor()
    res = pred.predict(forest, WeatherPoint(8.0, 90.0, 30.0, 35.0), horizon_min=30)
    g = np.asarray(res["relative_concentration_grid"], dtype=np.float32)

    assert res["is_estimate"] is True and res["is_measured_aqi"] is False
    # Downwind East of source (col 28) must exceed upwind West of source (col 12)
    assert g[32, 28] > g[32, 12]
    # Symmetric lateral dispersion around centerline row 32 on flat uniform terrain
    assert abs(float(g[30, 28]) - float(g[34, 28])) < 1e-4


def test_model_07_validation_and_api() -> None:
    rep = run_model_07_validation()
    assert MODEL_07_EVAL_PATH.exists()
    assert MODEL_07_SAMPLE_PATH.exists()
    assert rep["east_60min"]["exposed_area_ha"] >= rep["east_30min"]["exposed_area_ha"]

    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 3})
        r1 = client.get("/api/model07/smoke?horizon_min=30")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["model_id"] == "MODEL_07_SMOKE_DISPERSION"
        assert len(d1["relative_concentration_grid"]) == 64

        r2 = client.get("/api/model07/evaluation")
        assert r2.status_code == 200
        assert "east_30min" in r2.json()
