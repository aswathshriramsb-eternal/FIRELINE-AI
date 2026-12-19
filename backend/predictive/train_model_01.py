"""CLI script to train, evaluate, and save Model 01 + generate the 64x64 risk map."""
from __future__ import annotations

import json
from pathlib import Path

from backend.core.config import ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest
from backend.predictive.model_01_ignition import (
    DEFAULT_RISK_MAP_PATH,
    Model01IgnitionService,
    train_and_evaluate_model_01,
)


def main() -> None:
    report = train_and_evaluate_model_01()
    svc = Model01IgnitionService()
    nilgiris_grid = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    if nilgiris_grid.exists():
        forest = VirtualForest.from_clean_grid(nilgiris_grid)
        is_real = True
    else:
        forest = VirtualForest.from_clean_grid()
        is_real = False
    wx = WeatherPoint(speed_ms=7.5, to_deg=70.0, temp_c=31.0, humidity_pct=32.0)
    svc.predict_raster(forest, wx, is_real_nilgiris=is_real, save_path=DEFAULT_RISK_MAP_PATH)
    print(json.dumps({"selected_model": report["selected_model"], "comparison": report["model_comparison"], "temporal": report["temporal_generalisation"]}, indent=2))


if __name__ == "__main__":
    main()
