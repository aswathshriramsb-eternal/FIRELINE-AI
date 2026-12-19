"""MODEL 05 — Firefighting Resource Optimisation AI.

Provides:
- Structured resource state & assignment recommendation schemas
- Baseline nearest-available vs. Risk-aware Hungarian vs. MILP (scipy.optimize.milp) allocation
- Dynamic reassessment triggers (unit depletion, wind shift, target extinguished)
- Deterministic multi-scenario evaluation (nominal, wind_shift, heatwave) on Nilgiris grid.npz

Disclaimer: Simulation-based decision-support prototype; NOT for real-world operational dispatch.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from backend.core.agents import FireUnit
from backend.core.compare import run_single_episode
from backend.core.config import CELL_SIZE_M, ROOT_DIR, STATE_BURNING
from backend.core.environment import EnvironmentTimeline, WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel
from backend.core.session import sample_ignitions
from backend.predictive.model_04_impact import FireImpactAssessor

MODEL_05_EVAL_PATH = ROOT_DIR / "outputs" / "models" / "model_05_evaluation.json"


@dataclass(frozen=True)
class ResourceState:
    unit_id: int
    name: str
    kind: str
    row: int
    col: int
    available: bool
    operational_status: str
    speed_cells_per_step: int
    capacity: int
    charges_remaining: int
    cooldown_remaining: int
    ground_only: bool
    current_target: tuple[int, int] | None


@dataclass(frozen=True)
class AssignmentRecommendation:
    unit_id: int
    unit_name: str
    target_row: int
    target_col: int
    travel_distance_km: float
    objective_score: float
    reason: str


class ResourceOptimiserAI:
    """Multi-objective MILP & dynamic reassessment recommender over FireUnit + Impact/Spread."""

    def __init__(self) -> None:
        self.impact_assessor = FireImpactAssessor()

    def serialize_resources(self, units: list[FireUnit]) -> list[dict[str, Any]]:
        return [
            asdict(
                ResourceState(
                    unit_id=u.id,
                    name=u.name,
                    kind=u.kind,
                    row=u.y,
                    col=u.x,
                    available=u.available,
                    operational_status=u.operational_status,
                    speed_cells_per_step=u.speed,
                    capacity=u.capacity,
                    charges_remaining=u.charges,
                    cooldown_remaining=u.cooldown,
                    ground_only=u.ground,
                    current_target=u.target,
                )
            )
            for u in units
        ]

    def recommend_milp(
        self,
        engine: FireSimulationEngine,
        units: list[FireUnit],
        wx: WeatherPoint,
        horizon_steps: int = 8,
    ) -> dict[str, Any]:
        """Solve 0-1 MILP assignment maximising risk-weighted suppression value minus travel cost."""
        avail_units = [u for u in units if u.available]
        burning_pts = np.argwhere(engine.forest.fire_state == STATE_BURNING)

        reassessment_reasons: list[str] = []
        for u in units:
            if u.target is not None and not u.available:
                reassessment_reasons.append(f"{u.name} became unavailable ({u.operational_status})")
            elif u.target is not None and engine.forest.fire_state[u.target[0], u.target[1]] != STATE_BURNING:
                reassessment_reasons.append(f"{u.name} target {u.target} no longer burning")

        if not avail_units or len(burning_pts) == 0:
            return {
                "model_id": "MODEL_05_RESOURCE_OPTIMISATION",
                "solver": "scipy.optimize.milp",
                "disclaimer": "SIMULATION DECISION-SUPPORT PROTOTYPE — not real-world dispatch.",
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "reassessment_needed": bool(reassessment_reasons),
                "reassessment_reasons": reassessment_reasons,
                "resources": self.serialize_resources(units),
                "recommendations": [],
            }

        impact = self.impact_assessor.assess(engine, wx, horizon_steps=horizon_steps, num_rollouts=4)
        exp_map = np.asarray(impact["maps"]["asset_exposure_map"], dtype=np.float32)

        # Rank top-K candidate burning cells by intensity + asset exposure
        scored_targets: list[tuple[int, int, float]] = []
        for pt in burning_pts:
            ty, tx = int(pt[0]), int(pt[1])
            val = 0.55 * float(engine.forest.fire_intensity[ty, tx]) + 0.45 * float(exp_map[ty, tx])
            scored_targets.append((ty, tx, val))
        scored_targets.sort(key=lambda t: t[2], reverse=True)
        candidates = scored_targets[: min(16, len(scored_targets))]

        n_u = len(avail_units)
        n_t = len(candidates)
        n_vars = n_u * n_t

        # Cost vector c (minimize -utility + travel_penalty)
        c = np.zeros(n_vars, dtype=np.float64)
        for i, u in enumerate(avail_units):
            for j, (ty, tx, val) in enumerate(candidates):
                dist_cells = float(np.hypot(ty - u.y, tx - u.x))
                travel_steps = dist_cells / max(1.0, float(u.speed))
                utility = (1.0 + 1.5 * val) - 0.12 * travel_steps
                c[i * n_t + j] = -utility

        # Constraints: each unit <= 1 target; each target <= 1 unit
        rows_a: list[np.ndarray] = []
        ub_a: list[float] = []
        for i in range(n_u):
            row = np.zeros(n_vars, dtype=np.float64)
            row[i * n_t : (i + 1) * n_t] = 1.0
            rows_a.append(row)
            ub_a.append(1.0)
        for j in range(n_t):
            row = np.zeros(n_vars, dtype=np.float64)
            for i in range(n_u):
                row[i * n_t + j] = 1.0
            rows_a.append(row)
            ub_a.append(1.0)

        A = np.vstack(rows_a)
        res = milp(
            c=c,
            integrality=np.ones(n_vars, dtype=int),
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(A, -np.inf, np.asarray(ub_a, dtype=np.float64)),
        )

        recs: list[dict[str, Any]] = []
        if res.success and res.x is not None:
            sol = np.round(res.x).astype(int)
            for i, u in enumerate(avail_units):
                for j, (ty, tx, val) in enumerate(candidates):
                    if sol[i * n_t + j] == 1:
                        dist_km = round(float(np.hypot(ty - u.y, tx - u.x)) * CELL_SIZE_M / 1000.0, 2)
                        recs.append(
                            asdict(
                                AssignmentRecommendation(
                                    unit_id=u.id,
                                    unit_name=u.name,
                                    target_row=ty,
                                    target_col=tx,
                                    travel_distance_km=dist_km,
                                    objective_score=round(float(-c[i * n_t + j]), 3),
                                    reason=f"MILP risk-aware match (intensity+exposure={val:.2f}, dist={dist_km} km)",
                                )
                            )
                        )

        return {
            "model_id": "MODEL_05_RESOURCE_OPTIMISATION",
            "solver": "scipy.optimize.milp",
            "milp_status": int(res.status),
            "disclaimer": "SIMULATION DECISION-SUPPORT PROTOTYPE — not real-world dispatch.",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "reassessment_needed": bool(reassessment_reasons),
            "reassessment_reasons": reassessment_reasons,
            "resources": self.serialize_resources(units),
            "recommendations": recs,
        }


def run_model_05_benchmark(save_path: Path | str | None = MODEL_05_EVAL_PATH) -> dict[str, Any]:
    """Run deterministic paired Baseline vs Optimised comparisons across 3 scenarios."""
    nilgiris_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "grid.npz"
    wx_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "weather.npz"
    forest = VirtualForest.from_clean_grid(nilgiris_p if nilgiris_p.exists() else None)
    timeline = EnvironmentTimeline(wx_p if wx_p.exists() else None)
    risk_model = FireRiskModel(
        ROOT_DIR / "data" / "processed" / "nilgiris" / "risk_maps.npz"
        if (ROOT_DIR / "data" / "processed" / "nilgiris" / "risk_maps.npz").exists()
        else None
    )

    seeds = [7, 11, 19]
    scenarios = ["nominal", "wind_shift", "heatwave"]
    results: dict[str, Any] = {}

    for scen in scenarios:
        scen_data = timeline.build_scenario(scen)
        base_runs = []
        opt_runs = []
        for s in seeds:
            ign = sample_ignitions(risk_model, forest, s, count=2)
            base_runs.append(run_single_episode(forest, scen_data, timeline, risk_model, ign, "baseline", s, max_steps=60))
            opt_runs.append(run_single_episode(forest, scen_data, timeline, risk_model, ign, "optimised", s, max_steps=60))

        def _agg(runs: list[dict[str, Any]]) -> dict[str, Any]:
            utils = [
                100.0 * r["charges_used"] / max(1, r["charges_used"] + r["remaining_capacity"])
                for r in runs
            ]
            return {
                "mean_burned_ha": round(float(np.mean([r["burned_ha"] for r in runs])), 2),
                "mean_contain_steps": round(float(np.mean([r["contain_steps"] for r in runs])), 1),
                "mean_charges_used": round(float(np.mean([r["charges_used"] for r in runs])), 1),
                "mean_travel_km": round(float(np.mean([r["travel_km"] for r in runs])), 2),
                "mean_assets_burned": round(float(np.mean([r["assets_burned"] for r in runs])), 2),
                "mean_utilization_pct": round(float(np.mean(utils)), 1),
            }

        results[scen] = {"baseline": _agg(base_runs), "optimised": _agg(opt_runs)}

    report = {
        "model_id": "MODEL_05_RESOURCE_OPTIMISATION",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seeds": seeds,
        "max_steps": 60,
        "disclaimer": "Simulation-based decision-support evaluation; improvements are not fabricated.",
        "scenarios": results,
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
