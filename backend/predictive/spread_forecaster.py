"""Module 2: Fire Spread Forecasting (separate forecast grid + uncertainty + hindcast validation).

Uses the existing FireSimulationEngine clone as its baseline physics propagator with
persistence weather (zero future leakage). Never modifies or animates the live engine.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from backend.core.config import GRID_SIZE, STATE_BURNING, STATE_UNBURNED
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine

SUPPORTED_HORIZONS: list[dict[str, Any]] = [
    {"steps": 3, "label": "30 min", "description": "3 × 10-min steps (near-term tactical)"},
    {"steps": 6, "label": "1 h", "description": "6 × 10-min steps (short-term)"},
    {"steps": 12, "label": "2 h", "description": "12 × 10-min steps (operational)"},
    {"steps": 18, "label": "3 h", "description": "18 × 10-min steps (extended outlook)"},
]


class SpreadForecaster:
    """Runs Monte Carlo look-ahead ensembles on cloned engine state to produce forecast & uncertainty grids."""

    def forecast(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        horizon_steps: int = 12,
        num_rollouts: int = 8,
        seed_offset: int = 0,
    ) -> dict[str, Any]:
        h_steps = max(1, min(int(horizon_steps), 24))
        rollouts = max(2, min(int(num_rollouts), 20))

        shape = (GRID_SIZE, GRID_SIZE)
        burning_now = (engine.forest.fire_state == STATE_BURNING).any()
        unburned_now = engine.forest.fire_state == STATE_UNBURNED

        if not burning_now:
            zeros = np.zeros(shape, dtype=np.float32)
            return {
                "horizon_steps": h_steps,
                "horizon_min": h_steps * 10,
                "num_rollouts": rollouts,
                "has_active_fire": False,
                "exposure_prob": zeros,
                "arrival_step": np.full(shape, float(h_steps + 1), dtype=np.float32),
                "uncertainty": zeros,
                "confidence": np.ones(shape, dtype=np.float32),
                "is_forecast": True,
                "note": "No active burning cells — forecast exposure is zero until ignition.",
            }

        hit_count = np.zeros(shape, dtype=np.float32)
        arr_sum = np.zeros(shape, dtype=np.float32)
        base_seed = 9000 + engine.step_count * 131 + int(seed_offset) * 17

        for k in range(rollouts):
            clone = engine.clone(base_seed + k)
            arr = np.full(shape, float(h_steps + 1), dtype=np.float32)
            for s in range(1, h_steps + 1):
                clone.step(wx, record_history=False)
                newly_reached = (clone.forest.fire_state != STATE_UNBURNED) & (arr > h_steps) & unburned_now
                arr[newly_reached] = float(s)
            hit_count += (arr <= h_steps).astype(np.float32)
            arr_sum += arr

        exposure_prob = (hit_count / float(rollouts)).astype(np.float32)
        # Exclude currently burning / already burned cells from future exposure forecast
        exposure_prob = np.where(unburned_now, exposure_prob, 0.0).astype(np.float32)
        arrival_step = (arr_sum / float(rollouts)).astype(np.float32)

        # Bernoulli ensemble uncertainty: 2 * sqrt(p * (1 - p)) in [0, 1] (max at p=0.5)
        uncertainty = np.where(
            unburned_now & (exposure_prob > 0.0),
            2.0 * np.sqrt(np.clip(exposure_prob * (1.0 - exposure_prob), 0.0, 0.25)),
            0.0,
        ).astype(np.float32)
        confidence = np.clip(1.0 - uncertainty, 0.0, 1.0).astype(np.float32)

        return {
            "horizon_steps": h_steps,
            "horizon_min": h_steps * 10,
            "num_rollouts": rollouts,
            "has_active_fire": True,
            "exposure_prob": exposure_prob,
            "arrival_step": arrival_step,
            "uncertainty": uncertainty,
            "confidence": confidence,
            "is_forecast": True,
            "note": (
                f"Monte Carlo ensemble ({rollouts} rollouts, persistence weather, {h_steps * 10} min horizon). "
                "FORECAST ONLY — not actual fire locations."
            ),
        }

    def evaluate_hindcast(
        self,
        engine_snapshot: FireSimulationEngine,
        wx: WeatherPoint,
        actual_weather_seq: list[WeatherPoint],
        horizon_steps: int = 12,
        num_rollouts: int = 8,
        actual_seed: int = 777,
    ) -> dict[str, Any]:
        """Compare a persistence-weather forecast against an independent actual-weather simulation run.

        Computes real spatial (Brier, IoU/CSI, Precision, Recall, F1) and temporal (arrival MAE) metrics.
        """
        h_steps = max(1, min(int(horizon_steps), len(actual_weather_seq)))
        unburned0 = engine_snapshot.forest.fire_state == STATE_UNBURNED

        fc = self.forecast(engine_snapshot, wx, horizon_steps=h_steps, num_rollouts=num_rollouts, seed_offset=5)
        p = fc["exposure_prob"]
        arr_pred = fc["arrival_step"]

        # Independent actual run (different seed, true evolving weather sequence)
        act_eng = engine_snapshot.clone(actual_seed)
        arr_act = np.full((GRID_SIZE, GRID_SIZE), float(h_steps + 1), dtype=np.float32)
        for s in range(1, h_steps + 1):
            act_eng.step(actual_weather_seq[s - 1], record_history=False)
            hit = (act_eng.forest.fire_state != STATE_UNBURNED) & (arr_act > h_steps) & unburned0
            arr_act[hit] = float(s)

        actual_hit = (arr_act <= h_steps) & unburned0
        pred_hit = (p >= 0.5) & unburned0

        flam_unb = unburned0 & engine_snapshot.forest.flammable
        brier = float(np.mean((p[flam_unb] - actual_hit[flam_unb].astype(np.float32)) ** 2)) if flam_unb.any() else 0.0

        tp = int((pred_hit & actual_hit).sum())
        fp = int((pred_hit & ~actual_hit).sum())
        fn = int((~pred_hit & actual_hit).sum())
        union = tp + fp + fn

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        iou = tp / union if union > 0 else 0.0

        both_hit = pred_hit & actual_hit
        arrival_mae_steps = (
            float(np.mean(np.abs(arr_pred[both_hit] - arr_act[both_hit]))) if both_hit.any() else None
        )

        # Compact overlap class grid: 0=neither, 1=true positive, 2=false alarm, 3=missed
        overlap = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int8)
        overlap[pred_hit & actual_hit] = 1
        overlap[pred_hit & ~actual_hit] = 2
        overlap[~pred_hit & actual_hit] = 3

        return {
            "horizon_steps": h_steps,
            "horizon_min": h_steps * 10,
            "num_rollouts": num_rollouts,
            "actual_new_burned_cells": int(actual_hit.sum()),
            "predicted_new_burned_cells_p50": int(pred_hit.sum()),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "brier_score": round(brier, 4),
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1_score": round(f1, 3),
            "iou_csi": round(iou, 3),
            "arrival_mae_steps": round(arrival_mae_steps, 2) if arrival_mae_steps is not None else None,
            "arrival_mae_min": round(arrival_mae_steps * 10.0, 1) if arrival_mae_steps is not None else None,
            "overlap_grid": overlap.ravel().tolist(),
            "pred_prob": np.round(p, 2).ravel().tolist(),
            "actual_hit": actual_hit.astype(np.int8).ravel().tolist(),
            "note": "Hindcast compares persistence-weather Monte Carlo forecast vs independent evolving-weather simulation.",
        }
