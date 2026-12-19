"""Tests for MODEL 11 — Explainable AI & Uncertainty Prediction Framework."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.predictive.model_11_xai import (
    MODEL_11_EVAL_PATH,
    MODEL_11_SAMPLE_PATH,
    run_model_11_validation,
)


def test_model_11_validation_consistency_and_api() -> None:
    rep = run_model_11_validation()
    assert MODEL_11_EVAL_PATH.exists()
    assert MODEL_11_SAMPLE_PATH.exists()
    assert rep["explanation_consistency"] == "PASS"
    assert rep["calibration_summary"]["random_forest"]["brier_score"] < rep["calibration_summary"]["heuristic_baseline"]["brier_score"]

    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 3})
        r1 = client.get("/api/model11/explain?y=28&x=28")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["model_id"] == "MODEL_11_EXPLAINABLE_AI_UNCERTAINTY"
        assert len(d1["uncertainty_maps"]["ignition_uncertainty_map"]) == 64
        assert len(d1["uncertainty_maps"]["forecast_uncertainty_map"]) == 64
        assert len(d1["data_quality"]["missing_data_warnings"]) >= 4

        r2 = client.get("/api/model11/evaluation")
        assert r2.status_code == 200
