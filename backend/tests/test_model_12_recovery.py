"""Tests for MODEL 12 — Post-Fire Damage & Ecological Recovery AI."""
from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.predictive.model_12_recovery import (
    MODEL_12_EVAL_PATH,
    MODEL_12_SAMPLE_PATH,
    classify_usgs_dnbr,
    compute_nbr,
    run_model_12_validation,
)


def test_nbr_and_usgs_dnbr_classification() -> None:
    nir_pre = np.array([[0.55, 0.50]], dtype=np.float32)
    swir_pre = np.array([[0.15, 0.15]], dtype=np.float32)
    nir_post = np.array([[0.20, 0.48]], dtype=np.float32)
    swir_post = np.array([[0.40, 0.16]], dtype=np.float32)

    dnbr = compute_nbr(nir_pre, swir_pre) - compute_nbr(nir_post, swir_post)
    assert classify_usgs_dnbr(float(dnbr[0, 0])) == "HIGH_SEVERITY"
    assert classify_usgs_dnbr(float(dnbr[0, 1])) == "UNBURNED"


def test_model_12_validation_and_api() -> None:
    rep = run_model_12_validation()
    assert MODEL_12_EVAL_PATH.exists()
    assert MODEL_12_SAMPLE_PATH.exists()
    assert rep["summary"]["affected_area_ha"] > 0.0

    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 4})
        r1 = client.get("/api/model12/postfire")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["model_id"] == "MODEL_12_POSTFIRE_DAMAGE_RECOVERY"
        assert len(d1["maps"]["burn_severity_map"]) == 64
        assert len(d1["maps"]["recovery_trend_map"]) == 64

        r2 = client.get("/api/model12/evaluation")
        assert r2.status_code == 200
