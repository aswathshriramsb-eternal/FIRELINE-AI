"""Validation and API tests for MODEL 09 — Evacuation Risk & Route Assessment AI."""
from __future__ import annotations

import json

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_09_evacuation import (
    MODEL_09_EVAL_PATH,
    MODEL_09_SAMPLE_PATH,
    EvacuationRouteAssessor,
    classify_route_exposure,
    load_study_road_segments,
)


def test_road_network_and_route_exposure() -> None:
    segs = load_study_road_segments()
    assert len(segs) > 0
    assert classify_route_exposure(0.1) == "LOW_OBSERVED_EXPOSURE"  # never 'SAFE'

    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(9.0, 75.0, 32.0, 26.0, -5.0)
    eng.ignite([(28, 28)])
    for _ in range(4):
        eng.step(wx)

    res = EvacuationRouteAssessor().assess(eng, wx, horizon_steps=8, save_path=MODEL_09_SAMPLE_PATH)
    assert MODEL_09_SAMPLE_PATH.exists()
    assert res["total_study_segments"] > 0
    assert len(res["route_exposure_map"]) == 64

    eval_rep = {
        "model_id": "MODEL_09_EVACUATION_ROUTE_ASSESSMENT",
        "total_study_segments": res["total_study_segments"],
        "affected_segments_count": res["affected_segments_count"],
        "route_data_completeness": res["route_data_completeness"],
        "route_comparison_available": res["route_comparison"]["available"],
        "uncertainty_indicator": res["uncertainty_indicator"],
    }
    MODEL_09_EVAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_09_EVAL_PATH.write_text(json.dumps(eval_rep, indent=2), encoding="utf-8")


def test_model_09_api() -> None:
    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 3})
        r1 = client.get("/api/model09/routes")
        assert r1.status_code == 200
        assert r1.json()["model_id"] == "MODEL_09_EVACUATION_ROUTE_ASSESSMENT"

        r2 = client.get("/api/model09/evaluation")
        assert r2.status_code == 200
