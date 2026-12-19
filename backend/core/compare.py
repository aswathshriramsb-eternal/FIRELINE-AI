"""Stage 7: Paired Baseline vs Optimised (and Ablation) Strategy Comparison Engine."""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from backend.core.agents import (
    DETECTION_DELAY_STEPS,
    REPLAN_INTERVAL_STEPS,
    create_fleet,
    plan_assign_only,
    plan_baseline,
    plan_optimised,
)
from backend.core.config import CELL_AREA_HA, CELL_AREA_KM2, HORIZON_STEPS
from backend.core.environment import EnvironmentTimeline, WeatherOverrides
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel
from backend.core.session import sample_ignitions

PLANNERS = {
    "baseline": plan_baseline,
    "optimised": plan_optimised,
    "assign_only": plan_assign_only,
}


def run_single_episode(
    base_forest: VirtualForest,
    scenario_data: dict[str, np.ndarray],
    timeline: EnvironmentTimeline,
    risk_model: FireRiskModel,
    ignitions: list[tuple[int, int]],
    strategy: str,
    seed: int,
    overrides: WeatherOverrides | None = None,
    max_steps: int = HORIZON_STEPS,
    capture_frames: bool = False,
) -> dict[str, Any]:
    """Run one reproducible episode with exact initial conditions and random seed."""
    forest = base_forest.clone()
    forest.reset_dynamic_state()
    engine = FireSimulationEngine(forest, seed=seed)
    engine.ignite(ignitions)
    units = create_fleet()
    planner = PLANNERS[strategy]
    every = REPLAN_INTERVAL_STEPS if strategy != "baseline" else 1
    prev_wx = None

    series_burned_km2: list[float] = []
    series_burning: list[int] = []
    frames: list[dict[str, Any]] = []

    for t in range(max_steps):
        wx = timeline.get_weather(scenario_data, t, overrides)
        for u in units:
            u.tick()
        if t >= DETECTION_DELAY_STEPS:
            shifted = prev_wx is not None and (
                abs((wx.to_deg - prev_wx.to_deg + 180.0) % 360.0 - 180.0) > 25.0
                or abs(wx.speed_ms - prev_wx.speed_ms) > 0.3 * max(prev_wx.speed_ms, 1.0)
            )
            if shifted or (t - DETECTION_DELAY_STEPS) % every == 0:
                planner(engine, units, wx, t, risk_model)
            prev_wx = wx
            for u in units:
                u.move(engine)
                u.act(engine, wx)

        st_metrics = engine.step(wx, record_history=False)
        series_burned_km2.append(st_metrics["burned_km2"])
        series_burning.append(st_metrics["burning_cells"])
        if capture_frames:
            frames.append({
                "fire_state": forest.fire_state.ravel().tolist(),
                "units": [[u.y, u.x, int(u.acted), u.charges] for u in units],
                "burned_km2": st_metrics["burned_km2"],
                "burning": st_metrics["burning_cells"],
            })
        if st_metrics["contained"]:
            break

    st = forest.fire_state
    affected = int(((st == 1) | (st == 2)).sum())
    result: dict[str, Any] = {
        "strategy": strategy,
        "seed": int(seed),
        "burned_ha": round(affected * CELL_AREA_HA, 2),
        "burned_km2": round(affected * CELL_AREA_KM2, 3),
        "contained": engine.contained,
        "contain_steps": int(engine.contained_step or max_steps),
        "contain_min": int((engine.contained_step or max_steps) * 10),
        "charges_used": int(sum(u.charges_used for u in units)),
        "remaining_capacity": int(sum(u.charges for u in units)),
        "completed_assignments": int(sum(u.completed_tasks for u in units)),
        "uncontained_active_cells": int((st == 1).sum()),
        "travel_km": round(sum(u.distance_cells for u in units) * 0.1, 2),
        "assets_burned": int((((st == 1) | (st == 2)) & (forest.asset > 0)).sum()),
        "firebreak_cells": int((st == 3).sum()),
        "series_burned_km2": series_burned_km2,
        "series_burning": series_burning,
    }
    if capture_frames:
        result["frames"] = frames
    return result


def compare_single_seed(
    base_forest: VirtualForest,
    timeline: EnvironmentTimeline,
    risk_model: FireRiskModel,
    scenario_id: str = "nominal",
    seed: int = 7,
    ignitions: list[tuple[int, int]] | None = None,
    overrides: WeatherOverrides | None = None,
) -> dict[str, Any]:
    """Compare Baseline, Optimised, and Assign-Only ablation on one identical seed."""
    sc_data = timeline.build_scenario(scenario_id)
    pts = ignitions if ignitions else sample_ignitions(risk_model, base_forest, seed, 3)

    out: dict[str, Any] = {}
    for strat in ("baseline", "optimised", "assign_only"):
        out[strat] = run_single_episode(
            base_forest=base_forest,
            scenario_data=sc_data,
            timeline=timeline,
            risk_model=risk_model,
            ignitions=pts,
            strategy=strat,
            seed=seed,
            overrides=overrides,
            capture_frames=False,
        )

    b, o = out["baseline"], out["optimised"]
    def pct_red(bv: float, ov: float) -> float:
        return round(100.0 * (bv - ov) / bv, 1) if bv > 0 else 0.0

    return {
        "scenario_id": scenario_id,
        "seed": int(seed),
        "ignitions": [list(p) for p in pts],
        "overrides": overrides.to_dict() if overrides else None,
        "strategies": out,
        "delta": {
            "burned_km2_reduction_pct": pct_red(b["burned_km2"], o["burned_km2"]),
            "contain_time_reduction_pct": pct_red(b["contain_steps"], o["contain_steps"]),
            "charges_reduction_pct": pct_red(b["charges_used"], o["charges_used"]),
            "travel_reduction_pct": pct_red(b["travel_km"], o["travel_km"]),
            "assets_reduction_pct": pct_red(b["assets_burned"], o["assets_burned"]),
        },
    }


def compare_batch(
    base_forest: VirtualForest,
    timeline: EnvironmentTimeline,
    risk_model: FireRiskModel,
    scenario_id: str = "nominal",
    num_seeds: int = 10,
) -> dict[str, Any]:
    """Multi-seed paired comparison with 95% t-CI and Wilcoxon signed-rank test."""
    n = max(2, min(int(num_seeds), 30))
    sc_data = timeline.build_scenario(scenario_id)
    per_seed: list[dict[str, Any]] = []
    for s in range(n):
        pts = sample_ignitions(risk_model, base_forest, s, 3)
        b = run_single_episode(base_forest, sc_data, timeline, risk_model, pts, "baseline", s)
        o = run_single_episode(base_forest, sc_data, timeline, risk_model, pts, "optimised", s)
        # Drop large per-step arrays for compact summary payload
        b_s = {k: v for k, v in b.items() if not k.startswith("series_")}
        o_s = {k: v for k, v in o.items() if not k.startswith("series_")}
        per_seed.append({"seed": s, "baseline": b_s, "optimised": o_s})

    metrics = ["burned_km2", "burned_ha", "contain_steps", "charges_used", "travel_km", "assets_burned"]
    summary: dict[str, Any] = {}
    for k in metrics:
        bv = np.array([r["baseline"][k] for r in per_seed], dtype=float)
        ov = np.array([r["optimised"][k] for r in per_seed], dtype=float)
        diff = bv - ov
        se = float(diff.std(ddof=1) / np.sqrt(n))
        if se > 0:
            ci = stats.t.interval(0.95, n - 1, loc=float(diff.mean()), scale=se)
        else:
            ci = (float(diff.mean()), float(diff.mean()))
        try:
            pval = float(stats.wilcoxon(bv, ov).pvalue)
        except ValueError:
            pval = 1.0
        summary[k] = {
            "baseline": round(float(bv.mean()), 3),
            "baseline_sd": round(float(bv.std(ddof=1)), 3),
            "optimised": round(float(ov.mean()), 3),
            "optimised_sd": round(float(ov.std(ddof=1)), 3),
            "improvement_pct": round(100.0 * float(diff.mean()) / float(bv.mean()), 1) if bv.mean() > 0 else 0.0,
            "diff_ci95": [round(float(ci[0]), 3), round(float(ci[1]), 3)],
            "wilcoxon_p": round(pval, 4),
        }

    summary["containment_rate"] = {
        "baseline": round(float(np.mean([r["baseline"]["contained"] for r in per_seed])), 2),
        "optimised": round(float(np.mean([r["optimised"]["contained"] for r in per_seed])), 2),
    }
    summary["win_rate_burned"] = round(
        float(np.mean([r["optimised"]["burned_ha"] < r["baseline"]["burned_ha"] for r in per_seed])), 2
    )
    return {
        "scenario_id": scenario_id,
        "seeds": n,
        "summary": summary,
        "per_seed": per_seed,
    }
