"""MODEL 02 — Wildfire Spread Forecasting AI (Baselines + Hybrid Physics-Assisted ML).

Supports:
- Persistence baseline forecast
- Physics-based FireSimulationEngine ensemble forecast (SpreadForecaster)
- Hybrid physics-assisted ML forecaster (HistGradientBoosting over spatial neighbour
  convolutions, physics spread probability, wind alignment, terrain, and fuel/moisture)
- Multi-horizon forecasting (10, 20, 30, 60 min, or any configurable 10-min step count)
- Non-leaking temporal-sequence evaluation: IoU, Precision, Recall, F1, burned-area error,
  symmetric mean perimeter distance (m), and arrival-time MAE (min).

Note: Deep learning (CNN/ConvLSTM) is intentionally omitted because PyTorch/TensorFlow
are not installed and multi-event real historical Nilgiris perimeter sequences are unavailable.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from scipy.ndimage import distance_transform_edt, uniform_filter
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score

from backend.core.config import CELL_AREA_HA, CELL_SIZE_M, GRID_SIZE, OUTPUTS_DIR, ROOT_DIR, STATE_BURNING, STATE_UNBURNED
from backend.core.environment import EnvironmentTimeline, WeatherPoint
from backend.core.fire_engine import FireSimulationEngine, _shift
from backend.core.forest import VirtualForest
from backend.predictive.spread_forecaster import SpreadForecaster

MODEL_DIR = OUTPUTS_DIR / "models"
MODEL_02_VERSION = "1.1.0"
MODEL_02_ARTIFACT = MODEL_DIR / "model_02_spread.joblib"
MODEL_02_EVAL = MODEL_DIR / "model_02_evaluation.json"
MODEL_02_SAMPLE = MODEL_DIR / "model_02_forecast_sample.json"

MODEL_02_FEATURES = [
    "physics_prob",
    "arrival_norm",
    "nbr_burn_3x3",
    "nbr_burn_5x5",
    "slope",
    "veg_density",
    "fuel_avail",
    "moisture",
    "wind_speed_ms",
    "wind_align_cos",
    "temp_c",
    "humidity_pct",
    "horizon_steps",
]


def _extract_cell_features(
    engine: FireSimulationEngine,
    wx: WeatherPoint,
    physics_prob: np.ndarray,
    arrival_step: np.ndarray,
    horizon_steps: int,
) -> np.ndarray:
    f = engine.forest
    burning = (f.fire_state == STATE_BURNING).astype(np.float32)
    nbr_3 = uniform_filter(burning, size=3, mode="constant") * 9.0
    nbr_5 = uniform_filter(burning, size=5, mode="constant") * 25.0

    # Cosine alignment between cell-to-nearest-fire vector and wind vector (approximated via gradient of burning field)
    gy, gx = np.gradient(uniform_filter(burning, size=5, mode="constant"))
    theta = math.radians(wx.to_deg)
    ex, ny = math.sin(theta), math.cos(theta)
    mag = np.hypot(gx, gy) + 1e-5
    # Gradient points toward fire source; spread direction is opposite (-gx, -gy)
    cos_align = np.clip(((-gx) * ex + gy * ny) / mag, -1.0, 1.0).astype(np.float32)

    h_norm = np.full((GRID_SIZE, GRID_SIZE), float(horizon_steps), dtype=np.float32)
    arr_norm = np.clip(arrival_step / max(1.0, float(horizon_steps + 1)), 0.0, 1.0).astype(np.float32)
    ws = np.full((GRID_SIZE, GRID_SIZE), float(wx.speed_ms), dtype=np.float32)
    tc = np.full((GRID_SIZE, GRID_SIZE), float(wx.temp_c), dtype=np.float32)
    rh = np.full((GRID_SIZE, GRID_SIZE), float(wx.humidity_pct), dtype=np.float32)

    return np.stack(
        [
            physics_prob.ravel(),
            arr_norm.ravel(),
            nbr_3.ravel(),
            nbr_5.ravel(),
            f.slope.ravel(),
            f.vegetation_density.ravel(),
            f.fuel_availability.ravel(),
            f.moisture.ravel(),
            ws.ravel(),
            cos_align.ravel(),
            tc.ravel(),
            rh.ravel(),
            h_norm.ravel(),
        ],
        axis=1,
    ).astype(np.float32)


def _perimeter_mask(mask: np.ndarray) -> np.ndarray:
    if not mask.any():
        return np.zeros_like(mask, dtype=bool)
    return mask & (
        ~_shift(mask, -1, 0, False)
        | ~_shift(mask, 1, 0, False)
        | ~_shift(mask, 0, -1, False)
        | ~_shift(mask, 0, 1, False)
    )


def _mean_perimeter_distance_m(pred_mask: np.ndarray, true_mask: np.ndarray) -> float:
    p_perim = _perimeter_mask(pred_mask)
    t_perim = _perimeter_mask(true_mask)
    if not p_perim.any() and not t_perim.any():
        return 0.0
    if not p_perim.any() or not t_perim.any():
        return float(GRID_SIZE * CELL_SIZE_M)
    dt_true = distance_transform_edt(~t_perim) * float(CELL_SIZE_M)
    dt_pred = distance_transform_edt(~p_perim) * float(CELL_SIZE_M)
    d1 = float(dt_true[p_perim].mean())
    d2 = float(dt_pred[t_perim].mean())
    return round(0.5 * (d1 + d2), 1)


def _summarize_forecast_geometry(
    pred_affected: np.ndarray,
    ignitions: list[tuple[int, int]],
) -> dict[str, Any]:
    perim_mask = _perimeter_mask(pred_affected)
    perim_cells = int(perim_mask.sum())
    area_ha = round(int(pred_affected.sum()) * CELL_AREA_HA, 2)
    dir_deg: float | None = None
    if pred_affected.any() and ignitions:
        ay, ax = np.where(pred_affected)
        iy0 = float(np.mean([p[0] for p in ignitions]))
        ix0 = float(np.mean([p[1] for p in ignitions]))
        cdy, cdx = float(ay.mean()) - iy0, float(ax.mean()) - ix0
        if math.hypot(cdy, cdx) > 1e-6:
            dir_deg = round(float(np.degrees(np.arctan2(cdx, -cdy)) % 360.0), 1)
    return {
        "predicted_affected_cells": int(pred_affected.sum()),
        "predicted_perimeter_cells": perim_cells,
        "predicted_perimeter_m": round(perim_cells * float(CELL_SIZE_M), 1),
        "estimated_affected_ha": area_ha,
        "predicted_spread_direction_deg": dir_deg,
    }


def _evaluate_binary_forecast(
    pred_mask: np.ndarray,
    true_mask: np.ndarray,
    arr_pred_steps: np.ndarray | None = None,
    arr_true_steps: np.ndarray | None = None,
) -> dict[str, Any]:
    yt = true_mask.ravel().astype(int)
    yp = pred_mask.ravel().astype(int)
    inter = int((pred_mask & true_mask).sum())
    union = int((pred_mask | true_mask).sum())
    iou = round(inter / max(1, union), 4)
    area_err_ha = round(abs(int(pred_mask.sum()) - int(true_mask.sum())) * CELL_AREA_HA, 2)
    perim_dist = _mean_perimeter_distance_m(pred_mask, true_mask)
    arr_mae_min: float | None = None
    if arr_pred_steps is not None and arr_true_steps is not None:
        both = true_mask & np.isfinite(arr_true_steps)
        if both.any():
            arr_mae_min = round(float(np.abs(arr_pred_steps[both] - arr_true_steps[both]).mean()) * 10.0, 1)
    return {
        "iou": iou,
        "precision": round(float(precision_score(yt, yp, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, yp, zero_division=0)), 4),
        "f1": round(float(f1_score(yt, yp, zero_division=0)), 4),
        "burned_area_error_ha": area_err_ha,
        "perimeter_distance_m": perim_dist,
        "arrival_time_mae_min": arr_mae_min,
    }


def _load_study_forest() -> VirtualForest:
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    return VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)


def train_and_evaluate_model_02(
    artifact_path: Path | str | None = None,
    eval_path: Path | str | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Train hybrid physics-assisted ML model on disjoint trajectories and evaluate against baselines."""
    forest = _load_study_forest()
    forecaster = SpreadForecaster()
    horizons = [1, 2, 3, 6]  # 10, 20, 30, 60 minutes

    # Disjoint training trajectories (no temporal overlap with test trajectories)
    train_configs = [
        (WeatherPoint(7.0, 80.0, 31.0, 32.0, -4.0), (28, 20), 101),
        (WeatherPoint(10.5, 45.0, 33.0, 25.0, -5.0), (40, 28), 102),
    ]
    X_rows: list[np.ndarray] = []
    y_rows: list[np.ndarray] = []

    for wx_tr, ign_tr, s_tr in train_configs:
        eng = FireSimulationEngine(forest.clone(), seed=s_tr)
        eng.ignite([ign_tr])
        for _ in range(4):
            eng.step(wx_tr, record_history=False)
        for h in horizons:
            unburned0 = eng.forest.fire_state == STATE_UNBURNED
            fc = forecaster.forecast(eng, wx_tr, horizon_steps=h, num_rollouts=6, seed_offset=s_tr)
            X_h = _extract_cell_features(eng, wx_tr, fc["exposure_prob"], fc["arrival_step"], h)
            # Independent ground-truth trajectory with different seed
            gt_eng = eng.clone(s_tr + 1000 + h)
            for _ in range(h):
                gt_eng.step(wx_tr, record_history=False)
            y_h = ((gt_eng.forest.fire_state != STATE_UNBURNED) & unburned0).ravel().astype(int)
            X_rows.append(X_h[unburned0.ravel()])
            y_rows.append(y_h[unburned0.ravel()])

    X_train = np.concatenate(X_rows, axis=0)
    y_train = np.concatenate(y_rows, axis=0)
    hybrid_clf = HistGradientBoostingClassifier(
        max_depth=4, learning_rate=0.06, max_iter=150, l2_regularization=0.5, random_state=seed
    ).fit(X_train, y_train)

    # Independent held-out validation trajectories (disjoint ignitions, evolving weather, different seeds)
    tl = EnvironmentTimeline()
    wx_seq_raw = tl.build_scenario("wind_shift")
    test_cases = [
        (ign, s_te) for ign, s_te in [((18, 22), 501), ((34, 30), 502)]
    ]

    eval_by_horizon: dict[str, Any] = {}
    for h in horizons:
        agg: dict[str, list[dict[str, Any]]] = {
            "persistence": [],
            "physics_ensemble": [],
            "hybrid_physics_ml": [],
        }
        for ign_te, s_te in test_cases:
            eng = FireSimulationEngine(forest.clone(), seed=s_te)
            eng.ignite([ign_te])
            for t in range(4):
                wx_t = WeatherPoint(
                    float(wx_seq_raw["speed"][t]),
                    float(wx_seq_raw["to_deg"][t]),
                    float(wx_seq_raw["temp"][t]),
                    float(wx_seq_raw["hum"][t]),
                    -5.0,
                )
                eng.step(wx_t, record_history=False)

            wx_now = WeatherPoint(
                float(wx_seq_raw["speed"][4]),
                float(wx_seq_raw["to_deg"][4]),
                float(wx_seq_raw["temp"][4]),
                float(wx_seq_raw["hum"][4]),
                -5.0,
            )
            unburned0 = eng.forest.fire_state == STATE_UNBURNED
            already_aff = ~unburned0

            # Actual evolving ground-truth rollout
            gt = eng.clone(s_te + 999)
            arr_true = np.full((GRID_SIZE, GRID_SIZE), np.nan, dtype=np.float32)
            for s in range(1, h + 1):
                wx_s = WeatherPoint(
                    float(wx_seq_raw["speed"][4 + s]),
                    float(wx_seq_raw["to_deg"][4 + s]),
                    float(wx_seq_raw["temp"][4 + s]),
                    float(wx_seq_raw["hum"][4 + s]),
                    -5.0,
                )
                gt.step(wx_s, record_history=False)
                newly = (gt.forest.fire_state != STATE_UNBURNED) & np.isnan(arr_true) & unburned0
                arr_true[newly] = float(s)
            true_aff = gt.forest.fire_state != STATE_UNBURNED

            # 1. Persistence baseline (no new spread beyond current affected)
            agg["persistence"].append(_evaluate_binary_forecast(already_aff, true_aff))

            # 2. Physics-based simulation ensemble
            fc = forecaster.forecast(eng, wx_now, horizon_steps=h, num_rollouts=6, seed_offset=s_te)
            phys_aff = already_aff | (fc["exposure_prob"] >= 0.4)
            agg["physics_ensemble"].append(
                _evaluate_binary_forecast(phys_aff, true_aff, fc["arrival_step"], arr_true)
            )

            # 3. Hybrid physics-assisted ML
            X_te = _extract_cell_features(eng, wx_now, fc["exposure_prob"], fc["arrival_step"], h)
            hyb_p = hybrid_clf.predict_proba(X_te)[:, 1].reshape(GRID_SIZE, GRID_SIZE)
            hyb_aff = already_aff | ((hyb_p >= 0.35) & unburned0)
            agg["hybrid_physics_ml"].append(
                _evaluate_binary_forecast(hyb_aff, true_aff, fc["arrival_step"], arr_true)
            )

        summary_h: dict[str, Any] = {}
        for m_name, rows in agg.items():
            summary_h[m_name] = {
                "iou": round(float(np.mean([r["iou"] for r in rows])), 4),
                "precision": round(float(np.mean([r["precision"] for r in rows])), 4),
                "recall": round(float(np.mean([r["recall"] for r in rows])), 4),
                "f1": round(float(np.mean([r["f1"] for r in rows])), 4),
                "burned_area_error_ha": round(float(np.mean([r["burned_area_error_ha"] for r in rows])), 2),
                "perimeter_distance_m": round(float(np.mean([r["perimeter_distance_m"] for r in rows])), 1),
                "arrival_time_mae_min": (
                    round(float(np.mean([r["arrival_time_mae_min"] for r in rows if r["arrival_time_mae_min"] is not None])), 1)
                    if any(r["arrival_time_mae_min"] is not None for r in rows)
                    else None
                ),
            }
        eval_by_horizon[f"{h * 10}min"] = summary_h

    report = {
        "model_id": "MODEL_02_WILDFIRE_SPREAD_FORECASTING",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "validation_design": "Disjoint scenario/ignition/seed trajectories with zero temporal sequence leakage (wind_shift weather on held-out cases)",
        "real_world_accuracy_claimed": False,
        "horizons_evaluated_min": [h * 10 for h in horizons],
        "features": MODEL_02_FEATURES,
        "evaluation_by_horizon": eval_by_horizon,
        "limitations": [
            "Deep learning (CNN/ConvLSTM) is omitted because PyTorch/TensorFlow are absent and multi-event real Nilgiris perimeter sequences are unavailable.",
            "Validation uses independent wind-shift simulation rollouts rather than observed historical Nilgiris fire perimeters.",
        ],
    }

    art_p = Path(artifact_path) if artifact_path else MODEL_02_ARTIFACT
    ev_p = Path(eval_path) if eval_path else MODEL_02_EVAL
    art_p.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"hybrid_model": hybrid_clf, "features": MODEL_02_FEATURES, "evaluation": report}, art_p)
    ev_p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


class Model02SpreadService:
    """Offline multi-interval spread forecasting service integrating Physics + Hybrid ML."""

    def __init__(self, artifact_path: Path | str | None = None) -> None:
        self.artifact_path = Path(artifact_path) if artifact_path else MODEL_02_ARTIFACT
        self.model_version = MODEL_02_VERSION
        self.artifact_loaded = False
        if not self.artifact_path.exists():
            train_and_evaluate_model_02(artifact_path=self.artifact_path)
        self.bundle: dict[str, Any] = joblib.load(self.artifact_path)
        if "hybrid_model" not in self.bundle or "evaluation" not in self.bundle:
            raise ValueError(f"Invalid Model 02 artefact schema in {self.artifact_path}")
        self.hybrid_model = self.bundle["hybrid_model"]
        self.evaluation: dict[str, Any] = self.bundle["evaluation"]
        self.forecaster = SpreadForecaster()
        self.artifact_loaded = True

    def forecast(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        horizon_min: int = 30,
        num_rollouts: int = 6,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        if engine.forest.elevation.shape != (GRID_SIZE, GRID_SIZE):
            raise ValueError(f"Expected {(GRID_SIZE, GRID_SIZE)} grid, got {engine.forest.elevation.shape}")
        if not all(np.isfinite([wx.temp_c, wx.humidity_pct, wx.speed_ms, wx.to_deg])):
            raise ValueError("WeatherPoint inputs must all be finite numeric values")
        if horizon_min < 10 or num_rollouts < 1:
            raise ValueError("horizon_min must be >= 10 and num_rollouts must be >= 1")
        h_steps = max(1, min(int(round(horizon_min / 10.0)), 24))
        fc = self.forecaster.forecast(engine, wx, horizon_steps=h_steps, num_rollouts=num_rollouts)
        unburned0 = engine.forest.fire_state == STATE_UNBURNED
        burning_now = engine.forest.fire_state == STATE_BURNING

        if not fc["has_active_fire"]:
            zeros = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
            return {
                "model_id": "MODEL_02_WILDFIRE_SPREAD_FORECASTING",
                "model_version": self.model_version,
                "artifact_loaded": self.artifact_loaded,
                "is_forecast": True,
                "forecast_timestamp": datetime.now(timezone.utc).isoformat(),
                "horizon_steps": h_steps,
                "horizon_min": h_steps * 10,
                "has_active_fire": False,
                "predicted_affected_cells": 0,
                "predicted_perimeter_cells": 0,
                "predicted_perimeter_m": 0.0,
                "estimated_affected_ha": 0.0,
                "predicted_spread_direction_deg": None,
                "probability_grid": zeros.tolist(),
                "uncertainty_grid": zeros.tolist(),
                "arrival_time_min_grid": fc["arrival_step"].tolist(),
                "note": "No active burning cells; spread forecast is zero until ignition.",
            }

        X = _extract_cell_features(engine, wx, fc["exposure_prob"], fc["arrival_step"], h_steps)
        sanitized_count = int((~np.isfinite(X)).sum())
        if sanitized_count > 0:
            X = np.nan_to_num(X, nan=0.0, posinf=1.0, neginf=0.0).astype(np.float32)
        hyb_prob = np.where(
            unburned0,
            self.hybrid_model.predict_proba(X)[:, 1].reshape(GRID_SIZE, GRID_SIZE),
            0.0,
        ).astype(np.float32)

        blended_prob = np.where(unburned0, 0.55 * fc["exposure_prob"] + 0.45 * hyb_prob, 0.0).astype(np.float32)
        pred_future_burn = blended_prob >= 0.35
        pred_affected = (~unburned0) | pred_future_burn
        geom = _summarize_forecast_geometry(pred_affected, engine.ignitions)
        arrival_min = np.where(pred_affected | burning_now, fc["arrival_step"] * 10.0, (h_steps + 1) * 10.0).astype(np.float32)

        out = {
            "model_id": "MODEL_02_WILDFIRE_SPREAD_FORECASTING",
            "model_version": self.model_version,
            "artifact_loaded": self.artifact_loaded,
            "sanitized_feature_count": sanitized_count,
            "is_forecast": True,
            "forecast_timestamp": datetime.now(timezone.utc).isoformat(),
            "horizon_steps": h_steps,
            "horizon_min": h_steps * 10,
            "has_active_fire": True,
            **geom,
            "probability_grid": np.round(blended_prob, 4).tolist(),
            "uncertainty_grid": np.round(fc["uncertainty"], 4).tolist(),
            "arrival_time_min_grid": np.round(arrival_min, 1).tolist(),
            "note": "FORECAST ONLY — strictly separate from observed and simulated fire states.",
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out
