"""Stage 4: AI Fire Risk Prediction Engine (ignition, vulnerability & live spread look-ahead)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from backend.core.config import DATA_CLEAN_DIR, GRID_SIZE, STATE_UNBURNED
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine


class FireRiskModel:
    """Combines spatial-block CV ML risk maps with live Monte Carlo spread forecasts."""

    def __init__(self, risk_path: Path | str | None = None, report_path: Path | str | None = None) -> None:
        r_path = Path(risk_path) if risk_path else DATA_CLEAN_DIR / "risk_maps.npz"
        m_path = Path(report_path) if report_path else DATA_CLEAN_DIR / "model_report.json"

        if r_path.exists():
            data = np.load(r_path)
            self.ignition_prob = np.asarray(data["ignition_prob"], dtype=np.float32)
            self.vulnerability = np.asarray(data["vulnerability"], dtype=np.float32)
            self.model_label = "HistGradientBoosting (4-fold spatial-block CV)"
            self.is_heuristic = False
        else:
            # Transparent heuristic fallback if no trained model artifacts are present
            self.ignition_prob = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
            self.vulnerability = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
            self.model_label = "Heuristic fallback (no trained risk_maps.npz found)"
            self.is_heuristic = True

        if m_path.exists():
            with open(m_path, "r", encoding="utf-8") as f:
                self.model_report: dict[str, Any] = json.load(f)
        else:
            self.model_report = {}

        # Normalize ignition probability for display heatmap [0, 1]
        ign_max = float(self.ignition_prob.max()) or 1.0
        self.ignition_norm = np.clip(self.ignition_prob / ign_max, 0.0, 1.0)

    def forecast_spread(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        num_rollouts: int = 4,
        horizon_steps: int = 12,
        seed: int = 0,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Run Monte Carlo look-ahead with persistence weather (zero future leakage).

        Returns:
            spread_prob (64x64): probability each cell burns within `horizon_steps`
            arrival_eta (64x64): mean arrival step (<= horizon_steps + 1)
            priority_map (64x64): combined priority protection risk [0, 1]
        """
        prob = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
        eta = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)

        burning_now = (engine.forest.fire_state == 1).any()
        if not burning_now:
            static_priority = np.clip(
                (0.45 * self.vulnerability + 0.35 * self.ignition_norm) * (1.0 + 1.5 * engine.forest.asset),
                0.0,
                1.0,
            ).astype(np.float32)
            return prob, np.full((GRID_SIZE, GRID_SIZE), float(horizon_steps + 1), dtype=np.float32), static_priority

        for k in range(num_rollouts):
            clone = engine.clone(seed * 131 + k)
            arr = np.full((GRID_SIZE, GRID_SIZE), float(horizon_steps + 1), dtype=np.float32)
            for h in range(horizon_steps):
                clone.step(wx, record_history=False)
                hit_mask = (clone.forest.fire_state != STATE_UNBURNED) & (arr > horizon_steps)
                arr[hit_mask] = float(h + 1)
            prob += (arr <= horizon_steps).astype(np.float32)
            eta += arr

        spread_prob = prob / float(num_rollouts)
        arrival_eta = eta / float(num_rollouts)

        unburned = (engine.forest.fire_state == STATE_UNBURNED).astype(np.float32)
        raw_priority = spread_prob * (0.3 + self.vulnerability) * (1.0 + 4.0 * engine.forest.asset) * unburned
        p_max = float(raw_priority.max()) or 1.0
        priority_map = np.clip(raw_priority / p_max, 0.0, 1.0).astype(np.float32)
        return spread_prob, arrival_eta, priority_map

    def risk_distribution(self, risk_map: np.ndarray, flammable_mask: np.ndarray | None = None) -> dict[str, Any]:
        """Summarize spatial risk map into Low / Moderate / High / Critical bands."""
        vals = risk_map[flammable_mask] if flammable_mask is not None else risk_map.ravel()
        total = max(1, int(vals.size))
        low = int((vals < 0.25).sum())
        mod = int(((vals >= 0.25) & (vals < 0.50)).sum())
        high = int(((vals >= 0.50) & (vals < 0.75)).sum())
        crit = int((vals >= 0.75).sum())
        return {
            "total_cells": total,
            "low": {"count": low, "pct": round(100.0 * low / total, 1)},
            "moderate": {"count": mod, "pct": round(100.0 * mod / total, 1)},
            "high": {"count": high, "pct": round(100.0 * high / total, 1)},
            "critical": {"count": crit, "pct": round(100.0 * crit / total, 1)},
            "mean": round(float(vals.mean()), 3),
            "max": round(float(vals.max()), 3),
        }

    def metadata(self) -> dict[str, Any]:
        return {
            "model_label": self.model_label,
            "is_heuristic": self.is_heuristic,
            "report": self.model_report,
        }
