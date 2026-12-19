"""Validation, sensitivity, numerical stability, and energy-identity tests for Model 03."""
from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest
from backend.predictive.model_03_behaviour import (
    HEAT_OF_COMBUSTION_KJ_KG,
    MODEL_03_EVAL_PATH,
    FireBehaviourPredictor,
    run_model_03_sensitivity_suite,
)


def test_model_03_sensitivity_stability_and_byram_identity() -> None:
    report = run_model_03_sensitivity_suite()
    assert MODEL_03_EVAL_PATH.exists()

    ws = report["sensitivity"]["wind_speed"]
    assert ws["0ms"]["mean_ros_m_min"] < ws["5ms"]["mean_ros_m_min"] < ws["10ms"]["mean_ros_m_min"]
    assert ws["0ms"]["mean_fireline_intensity_kw_m"] < ws["10ms"]["mean_fireline_intensity_kw_m"]

    sl = report["sensitivity"]["slope_deg"]
    assert sl["0deg"]["mean_ros_m_min"] < sl["10deg"]["mean_ros_m_min"] < sl["20deg"]["mean_ros_m_min"] < sl["30deg"]["mean_ros_m_min"]

    ms = report["sensitivity"]["moisture_pct"]
    assert ms["8pct"]["mean_fireline_intensity_kw_m"] > ms["18pct"]["mean_fireline_intensity_kw_m"] > ms["30pct"]["mean_fireline_intensity_kw_m"]
    assert ms["45pct"]["mean_fireline_intensity_kw_m"] == 0.0
    assert ms["45pct"]["extinguished_by_moisture_cells"] == 4096

    vg = report["sensitivity"]["vegetation_type"]
    assert vg["grassland"]["mean_ros_m_min"] > vg["dense_forest"]["mean_ros_m_min"]
    assert vg["dense_forest"]["mean_fuel_consumed_t_ha"] > vg["grassland"]["mean_fuel_consumed_t_ha"]

    # Numerical stability & exact Byram energy identity I_B = H * w_c * (R / 60)
    pred = FireBehaviourPredictor()
    forest = VirtualForest.from_clean_grid()
    res = pred.evaluate_grid(forest, WeatherPoint(12.0, 45.0, 38.0, 15.0))
    ros = np.asarray(res["grids"]["ros_m_min"], dtype=np.float32)
    wc = np.asarray(res["grids"]["fuel_consumed_kg_m2"], dtype=np.float32)
    ib = np.asarray(res["grids"]["fireline_intensity_kw_m"], dtype=np.float32)
    assert np.all(np.isfinite(ros)) and np.all(np.isfinite(ib))
    expected_ib = HEAT_OF_COMBUSTION_KJ_KG * wc * (ros / 60.0)
    assert float(np.abs(ib - expected_ib).max()) < 3.0  # within 3-decimal JSON rounding (<0.2%)


def test_model_03_api_integration() -> None:
    with TestClient(app) as client:
        r1 = client.get("/api/model03/behaviour")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["model_id"] == "MODEL_03_FIRE_BEHAVIOUR_INTENSITY"
        assert len(d1["grids"]["fireline_intensity_kw_m"]) == 64

        r2 = client.get("/api/model03/evaluation")
        assert r2.status_code == 200
        assert "sensitivity" in r2.json()
