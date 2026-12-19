"""CLI script to train, evaluate, and persist Model 02 + generate a 30-min forecast sample."""
from __future__ import annotations

import json

from backend.core.config import ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_02_spread import (
    MODEL_02_SAMPLE,
    Model02SpreadService,
    train_and_evaluate_model_02,
)


def main() -> None:
    report = train_and_evaluate_model_02()
    svc = Model02SpreadService()
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(speed_ms=9.0, to_deg=75.0, temp_c=32.0, humidity_pct=26.0, moisture_offset_pct=-5.0)
    eng.ignite([(24, 24)])
    for _ in range(4):
        eng.step(wx)
    sample = svc.forecast(eng, wx, horizon_min=30, save_path=MODEL_02_SAMPLE)
    print(
        json.dumps(
            {
                "evaluation_by_horizon": report["evaluation_by_horizon"],
                "sample_30min": {
                    "predicted_affected_cells": sample["predicted_affected_cells"],
                    "predicted_perimeter_m": sample["predicted_perimeter_m"],
                    "estimated_affected_ha": sample["estimated_affected_ha"],
                    "predicted_spread_direction_deg": sample["predicted_spread_direction_deg"],
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
