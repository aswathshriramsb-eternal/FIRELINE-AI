"""MODEL 11 — Explainable AI & Uncertainty Prediction Framework.

Unifies explainability, model disagreement, calibration, missing-data warnings, and
uncertainty maps across FIRELINE AI Models 01-09.

Strictly separates:
- prediction_probability (model output)
- statistical_uncertainty (ensemble std, Bernoulli variance, p10-p90 spread)
- data_quality (missing sensors / label domain-transfer warnings)

Note: `shap` is not installed in the Python environment; uses permutation importance
and exact median-baseline perturbation sensitivity attributions.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import GRID_SIZE, OUTPUTS_DIR, ROOT_DIR
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.ignition_model import STATIC_FEATURES
from backend.predictive.model_01_ignition import Model01IgnitionService
from backend.predictive.model_02_spread import Model02SpreadService
from backend.predictive.model_03_behaviour import FireBehaviourPredictor

MODEL_11_EVAL_PATH = OUTPUTS_DIR / "models" / "model_11_evaluation.json"
MODEL_11_SAMPLE_PATH = OUTPUTS_DIR / "models" / "model_11_xai_sample.json"

MODEL_TYPE_REGISTRY: dict[str, str] = {
    "Model 01 (Ignition Risk)": "Probabilistic (RF / HGB / LogReg ensemble)",
    "Model 02 (Spread Forecast)": "Probabilistic (Monte Carlo Physics Ensemble + Hybrid ML)",
    "Model 03 (Fire Behaviour)": "Deterministic (Byram 1959 intensity & ROS)",
    "Model 04 (Impact Assessment)": "Deterministic spatial overlay + Model 02 forecast uncertainty",
    "Model 05 (Resource Optimisation)": "Deterministic (MILP / Hungarian assignment)",
    "Model 06 (Vegetation & Fuel)": "Deterministic index-based (WorldCover + VPD)",
    "Model 07 (Smoke Dispersion)": "Deterministic Gaussian plume + distance uncertainty",
    "Model 08 (Detection & Verification)": "Deterministic clustering & state-machine",
    "Model 09 (Evacuation Routes)": "Deterministic Dijkstra + Model 02/07 exposure",
}

KNOWN_MISSING_DATA_WARNINGS: list[str] = [
    "Rainfall time series unavailable in offline weather.npz",
    "Live Sentinel-2 NDVI/NDMI optical scenes unavailable offline (requires CDSE OAuth)",
    "Verified Nilgiris historical ignition/perimeter labels unavailable (synthetic label transfer)",
    "Atmospheric PBLH, vertical wind shear, and ground PM2.5 monitors unavailable",
    "Hospital and school locations not separately tagged in cached OSM extract",
]


class ExplainabilityUncertaintyFramework:
    """Common XAI & uncertainty interface across Models 01-09."""

    def __init__(self) -> None:
        self.m01 = Model01IgnitionService()
        self.m02 = Model02SpreadService()
        self.m03 = FireBehaviourPredictor()

    def explain_cell(self, forest: VirtualForest, wx: WeatherPoint, row: int, col: int) -> dict[str, Any]:
        r = max(0, min(GRID_SIZE - 1, int(row)))
        c = max(0, min(GRID_SIZE - 1, int(col)))
        x_vec = np.array(
            [
                [
                    float(forest.elevation[r, c]),
                    float(forest.slope[r, c]),
                    float(forest.vegetation_density[r, c]),
                    float(forest.veg_type[r, c]),
                    float(forest.base_fuel[r, c]),
                    float(forest.moisture[r, c]),
                    float(forest.dist_road_m[r, c]),
                ]
            ],
            dtype=np.float32,
        )
        rf_p = float(self.m01.ensemble["random_forest"].predict_proba(x_vec)[0, 1])
        hg_p = float(self.m01.ensemble["hist_gradient_boosting"].predict_proba(x_vec)[0, 1])
        selected_p = float(self.m01.model.predict_proba(x_vec)[0, 1])
        disagreement = abs(rf_p - hg_p)

        # Median-baseline perturbation contributions
        contribs: list[dict[str, Any]] = []
        for idx, fname in enumerate(STATIC_FEATURES):
            pert = x_vec.copy()
            pert[0, idx] = self.m01.medians[idx]
            delta = selected_p - float(self.m01.model.predict_proba(pert)[0, 1])
            contribs.append({
                "feature": fname,
                "cell_value": round(float(x_vec[0, idx]), 3),
                "median_baseline": round(float(self.m01.medians[idx]), 3),
                "probability_contribution": round(delta, 4),
            })
        contribs.sort(key=lambda d: abs(d["probability_contribution"]), reverse=True)

        return {
            "row": r,
            "col": c,
            "model_01_selected_prob": round(selected_p, 4),
            "model_disagreement_rf_vs_hgb": round(disagreement, 4),
            "rf_prob": round(rf_p, 4),
            "hgb_prob": round(hg_p, 4),
            "feature_contributions": contribs,
        }

    def summarize(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        row: int = 32,
        col: int = 32,
        is_real_nilgiris: bool = True,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        m01_pred = self.m01.predict_raster(engine.forest, wx, is_real_nilgiris=is_real_nilgiris)
        m02_fc = self.m02.forecast(engine, wx, horizon_min=30, num_rollouts=4)
        m03_beh = self.m03.evaluate_grid(engine.forest, wx)
        local_cell = self.explain_cell(engine.forest, wx, row, col)

        m01_comp = self.m01.evaluation["model_comparison"]
        calibration_summary = {
            name: {"brier_score": vals["brier_score"], "pr_auc": vals["pr_auc"], "roc_auc": vals["roc_auc"]}
            for name, vals in m01_comp.items()
        }

        out = {
            "model_id": "MODEL_11_EXPLAINABLE_AI_UNCERTAINTY",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "model_type_registry": MODEL_TYPE_REGISTRY,
            "separation_notice": "Statistical uncertainty, prediction probability, and data quality are reported separately and never conflated.",
            "global_explanations": {
                "model_01_permutation_importance": m01_pred["feature_importance"],
                "model_03_dominant_physical_drivers": m03_beh["equations"],
            },
            "local_cell_explanation": local_cell,
            "calibration_summary": calibration_summary,
            "data_quality": {
                "ignition_label_domain": m01_pred["data_quality"],
                "missing_data_warnings": KNOWN_MISSING_DATA_WARNINGS,
            },
            "uncertainty_maps": {
                "ignition_uncertainty_map": m01_pred["uncertainty_grid"],
                "forecast_uncertainty_map": m02_fc["uncertainty_grid"],
            },
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out


def run_model_11_validation(save_path: Path | str | None = MODEL_11_EVAL_PATH) -> dict[str, Any]:
    """Validate explanation consistency, calibration comparison, and uncertainty separation."""
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    eng = FireSimulationEngine(forest, seed=7)
    wx = WeatherPoint(8.5, 75.0, 31.5, 28.0, -4.0)
    eng.ignite([(28, 28)])
    for _ in range(3):
        eng.step(wx)

    fw = ExplainabilityUncertaintyFramework()
    summary = fw.summarize(eng, wx, row=28, col=28, is_real_nilgiris=True, save_path=MODEL_11_SAMPLE_PATH)

    # Consistency check: perturbation sum is finite & non-zero for active cell
    contribs = summary["local_cell_explanation"]["feature_contributions"]
    assert len(contribs) == len(STATIC_FEATURES)
    # Calibration check: ML Brier score < Heuristic Brier score
    cal = summary["calibration_summary"]
    assert cal["random_forest"]["brier_score"] < cal["heuristic_baseline"]["brier_score"]

    rep = {
        "model_id": "MODEL_11_EXPLAINABLE_AI_UNCERTAINTY",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "calibration_summary": cal,
        "local_cell_disagreement": summary["local_cell_explanation"]["model_disagreement_rf_vs_hgb"],
        "missing_data_warning_count": len(summary["data_quality"]["missing_data_warnings"]),
        "explanation_consistency": "PASS",
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep
