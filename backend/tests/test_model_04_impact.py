"""Geospatial alignment, CRS projection, boundary, and scoring tests for Model 04."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import GRID_SIZE, ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_04_impact import (
    MODEL_04_EVAL_PATH,
    MODEL_04_SAMPLE_PATH,
    FireImpactAssessor,
    classify_impact_severity,
    latlon_to_grid_rc,
)


def test_crs_projection_and_boundary_handling() -> None:
    # Center of Nilgiris Ooty-Coonoor study area should map inside 64x64 grid
    rc = latlon_to_grid_rc(11.3820, 76.7420)
    assert rc is not None
    assert 0 <= rc[0] < GRID_SIZE and 0 <= rc[1] < GRID_SIZE
    # Far outside coordinates must return None (never silently clamp out-of-bounds assets)
    assert latlon_to_grid_rc(13.0827, 80.2707) is None  # Chennai


def test_impact_assessment_and_api() -> None:
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(9.0, 75.0, 32.0, 26.0, -5.0)
    eng.ignite([(26, 26)])
    for _ in range(5):
        eng.step(wx)

    assessor = FireImpactAssessor()
    res = assessor.assess(eng, wx, horizon_steps=8, num_rollouts=4, save_path=MODEL_04_SAMPLE_PATH)
    assert MODEL_04_SAMPLE_PATH.exists()
    assert res["crs_metric"] == "EPSG:32643"
    assert res["asset_coverage"]["hospitals_and_schools"] == "unavailable_in_cached_osm_extract (not invented)"
    assert len(res["maps"]["asset_exposure_map"]) == 64
    assert len(res["maps"]["impact_severity_map"]) == 64
    assert classify_impact_severity(0.80) == "CRITICAL"
    assert classify_impact_severity(0.0) == "NONE"

    # Save concise evaluation report
    eval_rep = {
        "model_id": "MODEL_04_FIRE_IMPACT_ASSESSMENT",
        "crs_check": "PASS (EPSG:4326 -> EPSG:32643, out-of-bounds rejected)",
        "summary": res["summary"],
        "asset_coverage": res["asset_coverage"],
        "environmental_exposure_report": res["environmental_exposure_report"],
    }
    MODEL_04_EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_04_EVAL_PATH.write_text(json.dumps(eval_rep, indent=2), encoding="utf-8")

    with TestClient(app) as client:
        r = client.get("/api/model04/impact")
        assert r.status_code == 200
        assert r.json()["model_id"] == "MODEL_04_FIRE_IMPACT_ASSESSMENT"
