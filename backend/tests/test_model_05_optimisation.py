"""Tests for MODEL 05 — Firefighting Resource Optimisation AI."""
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.agents import create_fleet
from backend.core.config import ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_05_optimisation import (
    MODEL_05_EVAL_PATH,
    ResourceOptimiserAI,
    run_model_05_benchmark,
)


def test_milp_optimiser_and_dynamic_reassessment() -> None:
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(8.0, 70.0, 31.0, 28.0)
    eng.ignite([(24, 24), (26, 28)])
    for _ in range(3):
        eng.step(wx)

    units = create_fleet()
    # Simulate one unit with an invalid target (already extinguished) to verify reassessment detection
    units[0].target = (0, 0)
    opt = ResourceOptimiserAI()
    rec = opt.recommend_milp(eng, units, wx, horizon_steps=6)
    assert rec["solver"] == "scipy.optimize.milp"
    assert rec["reassessment_needed"] is True
    assert len(rec["resources"]) == 6
    assert len(rec["recommendations"]) > 0
    # Ensure 1-target-per-unit constraint respected
    assigned_ids = [r["unit_id"] for r in rec["recommendations"]]
    assert len(assigned_ids) == len(set(assigned_ids))


def test_model_05_benchmark_and_api() -> None:
    report = run_model_05_benchmark()
    assert MODEL_05_EVAL_PATH.exists()
    assert "nominal" in report["scenarios"]
    assert "wind_shift" in report["scenarios"]
    assert "heatwave" in report["scenarios"]

    with TestClient(app) as client:
        client.post("/api/step", json={"steps": 3})
        r1 = client.get("/api/model05/recommend")
        assert r1.status_code == 200
        assert r1.json()["model_id"] == "MODEL_05_RESOURCE_OPTIMISATION"

        r2 = client.get("/api/model05/evaluation")
        assert r2.status_code == 200
        assert "scenarios" in r2.json()
