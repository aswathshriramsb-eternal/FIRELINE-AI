"""Stage 3 Orchestrator: connects Ignition Model, Spread Forecaster, and Vulnerable Regions."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import OUTPUTS_DIR
from backend.core.environment import EnvironmentTimeline, WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.ignition_model import IgnitionRiskPredictor, categorize_risk
from backend.predictive.spread_forecaster import SUPPORTED_HORIZONS, SpreadForecaster
from backend.predictive.vulnerability import VulnerableRegionIdentifier


class PredictiveAIService:
    """Read-only predictive intelligence layer separate from simulation & agent execution."""

    def __init__(self, base_forest: VirtualForest, timeline: EnvironmentTimeline) -> None:
        self.ignition_model = IgnitionRiskPredictor()
        self.forecaster = SpreadForecaster()
        self.vuln_id = VulnerableRegionIdentifier(base_forest)
        self.timeline = timeline
        self._cache_key: tuple[Any, ...] | None = None
        self._cache_payload: dict[str, Any] | None = None

    def predict(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        horizon_steps: int = 12,
        num_rollouts: int = 6,
    ) -> dict[str, Any]:
        key = (
            engine.step_count,
            engine.seed,
            round(wx.speed_ms, 2),
            round(wx.to_deg, 1),
            round(wx.temp_c, 1),
            round(wx.humidity_pct, 1),
            round(wx.moisture_offset_pct, 1),
            int((engine.forest.fire_state == 1).sum()),
            int((engine.forest.fire_state == 2).sum()),
            int(horizon_steps),
            int(num_rollouts),
        )
        if key == self._cache_key and self._cache_payload is not None:
            return self._cache_payload

        t0 = time.perf_counter()
        ign_score, excluded_mask = self.ignition_model.predict(engine.forest, wx)
        fc = self.forecaster.forecast(engine, wx, horizon_steps=horizon_steps, num_rollouts=num_rollouts)
        ranked_regions = self.vuln_id.rank_regions(engine.forest, ign_score, fc["exposure_prob"])

        # Summary distribution over eligible unburned cells
        eligible = ~excluded_mask
        vals = ign_score[eligible] if eligible.any() else np.array([0.0], dtype=np.float32)
        tot = max(1, int(vals.size))
        ign_dist = {
            "eligible_cells": int(eligible.sum()),
            "excluded_cells": int(excluded_mask.sum()),
            "low": int((vals < 0.25).sum()),
            "moderate": int(((vals >= 0.25) & (vals < 0.50)).sum()),
            "high": int(((vals >= 0.50) & (vals < 0.75)).sum()),
            "critical": int((vals >= 0.75).sum()),
            "low_pct": round(100.0 * float((vals < 0.25).sum()) / tot, 1),
            "moderate_pct": round(100.0 * float(((vals >= 0.25) & (vals < 0.50)).sum()) / tot, 1),
            "high_pct": round(100.0 * float(((vals >= 0.50) & (vals < 0.75)).sum()) / tot, 1),
            "critical_pct": round(100.0 * float((vals >= 0.75).sum()) / tot, 1),
        }

        payload = {
            "is_prediction": True,
            "disclaimer": "All layers below are AI/probabilistic PREDICTIONS — never actual fire locations.",
            "compute_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "step": engine.step_count,
            "active_model": self.ignition_model.active_model_name,
            "horizon_steps": fc["horizon_steps"],
            "horizon_min": fc["horizon_min"],
            "num_rollouts": fc["num_rollouts"],
            "has_active_fire": fc["has_active_fire"],
            "supported_horizons": SUPPORTED_HORIZONS,
            "forecast_note": fc["note"],
            "ignition_risk": np.round(ign_score, 3).ravel().tolist(),
            "ignition_excluded": excluded_mask.astype(np.int8).ravel().tolist(),
            "ignition_distribution": ign_dist,
            "forecast_exposure": np.round(fc["exposure_prob"], 3).ravel().tolist(),
            "forecast_uncertainty": np.round(fc["uncertainty"], 3).ravel().tolist(),
            "forecast_confidence": np.round(fc["confidence"], 3).ravel().tolist(),
            "forecast_arrival_step": np.round(fc["arrival_step"], 1).ravel().tolist(),
            "asset_mask": np.round(self.vuln_id.asset_mask, 2).ravel().tolist(),
            "vulnerable_regions": ranked_regions,
            "assets_note": "Demonstration asset polygons (settlements, depot, roads, dense protected forest).",
        }
        self._cache_key = key
        self._cache_payload = payload
        return payload

    def explain_cell(self, engine: FireSimulationEngine, wx: WeatherPoint, y: int, x: int, horizon_steps: int = 12) -> dict[str, Any]:
        pred = self.predict(engine, wx, horizon_steps=horizon_steps)
        idx = y * 64 + x
        ign_val = float(pred["ignition_risk"][idx])
        exp_val = float(pred["forecast_exposure"][idx])
        unc_val = float(pred["forecast_uncertainty"][idx])
        conf_val = float(pred["forecast_confidence"][idx])
        arr_val = float(pred["forecast_arrival_step"][idx])

        ex = self.ignition_model.explain_cell(engine.forest, wx, ign_val, y, x)
        return {
            "y": y,
            "x": x,
            "is_prediction": True,
            "ignition_risk": ign_val,
            "ignition_category": ex["category"],
            "ignition_reason": ex["reason"],
            "forecast_exposure": exp_val,
            "forecast_uncertainty": unc_val,
            "forecast_confidence": conf_val,
            "forecast_arrival_step": arr_val if exp_val > 0 else None,
            "forecast_horizon_min": horizon_steps * 10,
            "category": categorize_risk(ign_val, excluded=ex["category"] == "excluded"),
        }

    def compare_forecast_vs_actual(
        self,
        engine: FireSimulationEngine,
        scenario_data: dict[str, np.ndarray],
        horizon_steps: int = 12,
        num_rollouts: int = 8,
    ) -> dict[str, Any]:
        wx0 = self.timeline.get_weather(scenario_data, engine.step_count)
        seq = [
            self.timeline.get_weather(scenario_data, engine.step_count + s)
            for s in range(1, horizon_steps + 1)
        ]
        return self.forecaster.evaluate_hindcast(
            engine_snapshot=engine,
            wx=wx0,
            actual_weather_seq=seq,
            horizon_steps=horizon_steps,
            num_rollouts=num_rollouts,
            actual_seed=engine.seed + 505,
        )

    def build_evaluation_report(
        self,
        base_forest: VirtualForest,
        scenario_id: str = "nominal",
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        """Generate a complete, honest Stage 3 evaluation report (zero fabricated numbers)."""
        sc_data = self.timeline.build_scenario(scenario_id)
        # Run a clean un-suppressed hindcast evaluation starting from 3 seeded ignitions after 4 steps
        forest = base_forest.clone()
        forest.reset_dynamic_state()
        eng = FireSimulationEngine(forest, seed=11)
        # Pick 3 deterministic flammable ignition spots spread across the grid
        candidates = [(18, 22), (34, 44), (48, 24)]
        ign = [(y, x) for y, x in candidates if forest.flammable[y, x]]
        if not ign:
            pts = np.argwhere(forest.flammable)
            ign = [(int(pts[0, 0]), int(pts[0, 1]))]
        eng.ignite(ign)
        for t in range(4):
            eng.step(self.timeline.get_weather(sc_data, t), record_history=False)

        hindcasts = {}
        for h in (3, 6, 12, 18):
            res = self.compare_forecast_vs_actual(eng, sc_data, horizon_steps=h, num_rollouts=8)
            hindcasts[f"{h}_steps_{h * 10}min"] = {
                k: v for k, v in res.items() if k not in ("overlap_grid", "pred_prob", "actual_hit")
            }

        report = {
            "stage": "Stage 3: Predictive AI & Wildfire Risk Intelligence",
            "ignition_cv_report": self.ignition_model.cv_report,
            "spread_hindcast_report": {
                "scenario_id": scenario_id,
                "initial_step": 4,
                "ignitions": [list(p) for p in ign],
                "rollouts_per_horizon": 8,
                "horizons": hindcasts,
            },
            "vulnerable_assets_note": "Demonstration asset layers (settlements, depot, roads, dense protected forest).",
        }
        out = Path(save_path) if save_path else OUTPUTS_DIR / "stage3_predictive_eval.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report
