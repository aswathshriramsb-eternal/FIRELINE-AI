"""Unit and integration tests for MODEL 01 — Fire Ignition Risk Prediction AI."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.predictive.model_01_ignition import (
    DEFAULT_ARTIFACT_PATH,
    DEFAULT_EVAL_PATH,
    DEFAULT_RISK_MAP_PATH,
    Model01IgnitionService,
    prepare_ignition_dataset,
)


def test_dataset_alignment_and_saved_artifacts() -> None:
    ds = prepare_ignition_dataset()
    assert ds["X"].shape == (4096, 7)
    assert ds["y"].shape == (4096,)
    assert ds["groups"].shape == (4096,)
    assert DEFAULT_ARTIFACT_PATH.exists()
    assert DEFAULT_EVAL_PATH.exists()
    assert DEFAULT_RISK_MAP_PATH.exists()


def test_model_01_offline_inference_and_api() -> None:
    svc = Model01IgnitionService()
    assert svc.evaluation["selected_model"] in (
        "logistic_regression",
        "random_forest",
        "hist_gradient_boosting",
    )
    assert svc.evaluation["real_world_accuracy_claimed"] is False

    with TestClient(app) as client:
        r_eval = client.get("/api/model01/evaluation")
        assert r_eval.status_code == 200
        ev = r_eval.json()
        assert "logistic_regression" in ev["model_comparison"]
        assert "random_forest" in ev["model_comparison"]
        assert "hist_gradient_boosting" in ev["model_comparison"]

        r_pred = client.get("/api/model01/predict")
        assert r_pred.status_code == 200
        pred = r_pred.json()
        assert pred["is_prediction"] is True
        assert pred["grid_shape"] == [64, 64]
        assert len(pred["risk_scores"]) == 64
        assert len(pred["risk_scores"][0]) == 64
        assert len(pred["uncertainty_grid"]) == 64
        assert pred["data_quality"] in ("real_env_synthetic_label_transfer", "synthetic_demo_env_and_labels")
        assert len(pred["feature_importance"]) == 7


def test_model_01_invalid_inputs_nan_sanitization_and_registry() -> None:
    import numpy as np
    import pytest
    from backend.core.config import DATA_CLEAN_DIR
    from backend.core.environment import WeatherPoint
    from backend.core.forest import VirtualForest

    svc = Model01IgnitionService()
    forest = VirtualForest.from_clean_grid(DATA_CLEAN_DIR / "grid.npz")
    wx = WeatherPoint(speed_ms=5.0, to_deg=90.0, temp_c=28.0, humidity_pct=35.0, moisture_offset_pct=0.0)

    # NaN sanitation check
    forest_nan = forest.clone()
    forest_nan.moisture[10, 10] = np.nan
    out = svc.predict_raster(forest_nan, wx, is_real_nilgiris=False)
    assert out["model_version"] == "1.1.0"
    assert out["artifact_loaded"] is True
    assert out["sanitized_feature_count"] >= 1
    assert np.all(np.isfinite(np.asarray(out["risk_scores"])))

    # Reproducibility check
    out2 = svc.predict_raster(forest_nan, wx, is_real_nilgiris=False)
    assert out["risk_scores"] == out2["risk_scores"]

    # Invalid weather rejection
    with pytest.raises(ValueError):
        svc.predict_raster(forest, WeatherPoint(speed_ms=-2.0, to_deg=90.0, temp_c=25.0, humidity_pct=50.0, moisture_offset_pct=0.0))

    with TestClient(app) as client:
        st = client.get("/api/models/status")
        assert st.status_code == 200
        body = st.json()
        assert body["total_models"] == 12
        m01 = [m for m in body["models"] if m["num"] == "01"][0]
        assert m01["artifact_loaded" if "artifact_loaded" in m01 else "artefact_status"]
        assert m01["real_world_validated"] is False
