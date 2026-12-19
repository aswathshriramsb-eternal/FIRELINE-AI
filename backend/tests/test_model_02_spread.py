"""Unit and API integration tests for MODEL 02 — Wildfire Spread Forecasting AI."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.predictive.model_02_spread import (
    MODEL_02_ARTIFACT,
    MODEL_02_EVAL,
    MODEL_02_SAMPLE,
    Model02SpreadService,
)


def test_model_02_artifacts_exist() -> None:
    assert MODEL_02_ARTIFACT.exists()
    assert MODEL_02_EVAL.exists()
    assert MODEL_02_SAMPLE.exists()
    svc = Model02SpreadService()
    ev = svc.evaluation
    assert ev["real_world_accuracy_claimed"] is False
    for h in ("10min", "20min", "30min", "60min"):
        assert h in ev["evaluation_by_horizon"]
        assert "persistence" in ev["evaluation_by_horizon"][h]
        assert "physics_ensemble" in ev["evaluation_by_horizon"][h]
        assert "hybrid_physics_ml" in ev["evaluation_by_horizon"][h]


def test_model_02_multi_horizon_api_forecast() -> None:
    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 3})

        ev = client.get("/api/model02/evaluation")
        assert ev.status_code == 200
        assert ev.json()["model_id"] == "MODEL_02_WILDFIRE_SPREAD_FORECASTING"

        f10 = client.get("/api/model02/forecast?horizon_min=10&rollouts=4")
        f60 = client.get("/api/model02/forecast?horizon_min=60&rollouts=4")
        assert f10.status_code == 200 and f60.status_code == 200
        d10, d60 = f10.json(), f60.json()
        assert d10["is_forecast"] is True
        assert d60["is_forecast"] is True
        assert d10["horizon_min"] == 10
        assert d60["horizon_min"] == 60
        assert d60["estimated_affected_ha"] >= d10["estimated_affected_ha"]
        assert len(d60["probability_grid"]) == 64
        assert len(d60["uncertainty_grid"]) == 64
        assert len(d60["arrival_time_min_grid"]) == 64


def test_model_02_invalid_inputs_and_nan_sanitization() -> None:
    import numpy as np
    import pytest
    from backend.core.config import DATA_CLEAN_DIR
    from backend.core.environment import WeatherPoint
    from backend.core.fire_engine import FireSimulationEngine
    from backend.core.forest import VirtualForest

    svc = Model02SpreadService()
    forest = VirtualForest.from_clean_grid(DATA_CLEAN_DIR / "grid.npz")
    eng = FireSimulationEngine(forest, seed=42)
    eng.ignite([(32, 32)])
    wx = WeatherPoint(speed_ms=6.0, to_deg=120.0, temp_c=30.0, humidity_pct=30.0, moisture_offset_pct=0.0)

    # Corrupt a feature cell with NaN and verify clean bounded output
    eng.forest.moisture[20, 20] = np.nan
    fc = svc.forecast(eng, wx, horizon_min=20, num_rollouts=3)
    assert fc["model_version"] == "1.1.0"
    assert fc["artifact_loaded"] is True
    assert fc["sanitized_feature_count"] >= 1
    assert np.all(np.isfinite(np.asarray(fc["probability_grid"])))

    # Invalid weather rejection
    with pytest.raises(ValueError):
        svc.forecast(eng, WeatherPoint(speed_ms=float("nan"), to_deg=0.0, temp_c=25.0, humidity_pct=40.0, moisture_offset_pct=0.0))
