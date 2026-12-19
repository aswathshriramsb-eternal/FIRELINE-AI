"""Live interactive Digital Twin simulation session manager."""
from __future__ import annotations

import time
from typing import Any

import numpy as np

from backend.core.agents import (
    DETECTION_DELAY_STEPS,
    REPLAN_INTERVAL_STEPS,
    FireUnit,
    create_fleet,
    plan_assign_only,
    plan_baseline,
    plan_optimised,
)
from backend.core.config import BASE_DEPOT, CELL_AREA_HA, CELL_AREA_KM2, GRID_SIZE, HORIZON_STEPS
from backend.core.environment import EnvironmentTimeline, WeatherOverrides, WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.core.risk_model import FireRiskModel

PLANNERS = {
    "baseline": plan_baseline,
    "optimised": plan_optimised,
    "assign_only": plan_assign_only,
}


def sample_ignitions(risk_model: FireRiskModel, forest: VirtualForest, seed: int, count: int = 3) -> list[tuple[int, int]]:
    """Sample well-separated ignition points weighted by ignition probability."""
    rng = np.random.default_rng(1000 + int(seed))
    p = (risk_model.ignition_prob * forest.flammable).ravel()
    total = float(p.sum())
    if total <= 0.0:
        p = forest.flammable.ravel().astype(np.float64)
        total = float(p.sum())
    p = p / total
    cells: list[tuple[int, int]] = []
    attempts = 0
    while len(cells) < count and attempts < 500:
        attempts += 1
        y, x = divmod(int(rng.choice(GRID_SIZE * GRID_SIZE, p=p)), GRID_SIZE)
        if all(np.hypot(y - cy, x - cx) > 14 for cy, cx in cells):
            cells.append((y, x))
    return cells


class TwinSession:
    """Holds one active Digital Twin simulation state with live control & What-If overrides."""

    def __init__(self, base_forest: VirtualForest, timeline: EnvironmentTimeline, risk_model: FireRiskModel) -> None:
        self.base_forest = base_forest
        self.timeline = timeline
        self.risk_model = risk_model

        self.seed: int = 7
        self.scenario_id: str = "nominal"
        self.strategy: str = "optimised"
        self.mode: str = "simulation"  # "simulation" | "what_if"
        self.overrides = WeatherOverrides()

        self.scenario_data: dict[str, np.ndarray] = {}
        self.forest: VirtualForest = base_forest.clone()
        self.engine: FireSimulationEngine = FireSimulationEngine(self.forest, seed=self.seed)
        self.units: list[FireUnit] = []
        self.prev_wx: WeatherPoint | None = None
        self.last_spread_prob: np.ndarray = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
        self.last_priority_map: np.ndarray = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
        self.custom_ignitions: list[tuple[int, int]] | None = None
        self.saved_runs: list[dict[str, Any]] = []
        self.last_step_ms: float = 0.0

        self.reset(seed=self.seed, scenario_id=self.scenario_id, strategy=self.strategy, auto_ignite=True)

    def reset(
        self,
        seed: int | None = None,
        scenario_id: str | None = None,
        strategy: str | None = None,
        mode: str | None = None,
        ignitions: list[tuple[int, int]] | None = None,
        overrides: WeatherOverrides | None = None,
        auto_ignite: bool = True,
    ) -> dict[str, Any]:
        if seed is not None:
            self.seed = int(seed)
        if scenario_id is not None:
            self.scenario_id = scenario_id
        if strategy is not None:
            if strategy not in PLANNERS:
                raise ValueError(f"Unknown strategy '{strategy}'")
            self.strategy = strategy
        if mode is not None:
            self.mode = mode
        if overrides is not None:
            self.overrides = overrides

        self.scenario_data = self.timeline.build_scenario(self.scenario_id)
        self.forest = self.base_forest.clone()
        self.forest.reset_dynamic_state()
        wx0 = self.timeline.get_weather(self.scenario_data, 0, self.overrides)
        self.forest.apply_environment(
            temp_c=wx0.temp_c,
            humidity_pct=wx0.humidity_pct,
            wind_speed_ms=wx0.speed_ms,
            wind_to_deg=wx0.to_deg,
            moisture_offset_pct=wx0.moisture_offset_pct,
        )

        self.engine = FireSimulationEngine(self.forest, seed=self.seed)
        self.units = create_fleet()
        self.prev_wx = None

        if ignitions is not None:
            self.custom_ignitions = [(int(y), int(x)) for y, x in ignitions]
            self.engine.ignite(self.custom_ignitions)
        elif auto_ignite:
            pts = self.custom_ignitions if self.custom_ignitions else sample_ignitions(self.risk_model, self.forest, self.seed, 3)
            self.engine.ignite(pts)
        else:
            self.custom_ignitions = []

        # Initial risk forecast for immediate overlay visibility
        sp, _, pr = self.risk_model.forecast_spread(self.engine, wx0, num_rollouts=4, horizon_steps=12, seed=0)
        self.last_spread_prob = sp
        self.last_priority_map = pr
        self.last_step_ms = 0.0
        return self.state_payload(include_static=True)

    def ignite_cell(self, y: int, x: int) -> dict[str, Any]:
        started = self.engine.ignite([(int(y), int(x))])
        if started:
            wx = self.current_weather()
            sp, _, pr = self.risk_model.forecast_spread(
                self.engine, wx, num_rollouts=4, horizon_steps=12, seed=self.engine.step_count
            )
            self.last_spread_prob = sp
            self.last_priority_map = pr
        return self.state_payload(include_static=False)

    def update_config(
        self,
        strategy: str | None = None,
        mode: str | None = None,
        overrides: WeatherOverrides | None = None,
    ) -> dict[str, Any]:
        if strategy is not None:
            if strategy not in PLANNERS:
                raise ValueError(f"Unknown strategy '{strategy}'")
            self.strategy = strategy
        if mode is not None:
            self.mode = mode
        if overrides is not None:
            self.overrides = overrides
            wx = self.current_weather()
            self.forest.apply_environment(
                temp_c=wx.temp_c,
                humidity_pct=wx.humidity_pct,
                wind_speed_ms=wx.speed_ms,
                wind_to_deg=wx.to_deg,
                moisture_offset_pct=wx.moisture_offset_pct,
            )
            # Re-compute live spread risk immediately so the user sees What-If impact!
            sp, _, pr = self.risk_model.forecast_spread(
                self.engine, wx, num_rollouts=4, horizon_steps=12, seed=self.engine.step_count
            )
            self.last_spread_prob = sp
            self.last_priority_map = pr
        return self.state_payload(include_static=False)

    def current_weather(self) -> WeatherPoint:
        return self.timeline.get_weather(self.scenario_data, self.engine.step_count, self.overrides)

    def step(self, steps: int = 1) -> dict[str, Any]:
        t0 = time.perf_counter()
        n = max(1, min(int(steps), 24))
        for _ in range(n):
            t = self.engine.step_count
            if t >= HORIZON_STEPS:
                break
            wx = self.current_weather()

            for u in self.units:
                u.tick()

            if t >= DETECTION_DELAY_STEPS:
                planner = PLANNERS[self.strategy]
                every = REPLAN_INTERVAL_STEPS if self.strategy != "baseline" else 1
                shifted = self.prev_wx is not None and (
                    abs((wx.to_deg - self.prev_wx.to_deg + 180.0) % 360.0 - 180.0) > 25.0
                    or abs(wx.speed_ms - self.prev_wx.speed_ms) > 0.3 * max(self.prev_wx.speed_ms, 1.0)
                )
                if shifted or (t - DETECTION_DELAY_STEPS) % every == 0:
                    sp, pr = planner(self.engine, self.units, wx, t, self.risk_model)
                    if sp is not None and pr is not None:
                        self.last_spread_prob = sp
                        self.last_priority_map = pr
                    elif self.strategy != "optimised" and (t % 2 == 0):
                        # Still refresh AI prediction heatmap for situational awareness
                        sp2, _, pr2 = self.risk_model.forecast_spread(
                            self.engine, wx, num_rollouts=3, horizon_steps=10, seed=t
                        )
                        self.last_spread_prob = sp2
                        self.last_priority_map = pr2

                self.prev_wx = wx
                for u in self.units:
                    u.move(self.engine)
                    u.act(self.engine, wx)

            stats = self.engine.step(wx, record_history=True)
            if stats["contained"]:
                break

        self.last_step_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return self.state_payload(include_static=False)

    def save_snapshot(self, label: str = "") -> dict[str, Any]:
        """Store current scenario run metrics for What-If side-by-side comparison."""
        st = self.forest.fire_state
        affected = int(((st == 1) | (st == 2)).sum())
        wx = self.current_weather()
        snap = {
            "id": len(self.saved_runs) + 1,
            "label": label or f"{self.scenario_id} / {self.strategy} (seed {self.seed})",
            "scenario_id": self.scenario_id,
            "strategy": self.strategy,
            "seed": self.seed,
            "steps": self.engine.step_count,
            "contained": self.engine.contained,
            "contained_step": self.engine.contained_step,
            "burned_ha": round(affected * CELL_AREA_HA, 2),
            "burned_km2": round(affected * CELL_AREA_KM2, 3),
            "charges_used": int(sum(u.charges_used for u in self.units)),
            "travel_km": round(sum(u.distance_cells for u in self.units) * 0.1, 2),
            "assets_burned": int((((st == 1) | (st == 2)) & (self.forest.asset > 0)).sum()),
            "weather": wx.to_dict(),
            "overrides": self.overrides.to_dict(),
        }
        self.saved_runs.append(snap)
        return snap

    def state_payload(self, include_static: bool = False) -> dict[str, Any]:
        f = self.forest
        st = f.fire_state
        burning_count = int((st == 1).sum())
        burned_only = int((st == 2).sum())
        total_affected = burning_count + burned_only
        assets_burned = int((((st == 1) | (st == 2)) & (f.asset > 0)).sum())
        mean_int = float(f.fire_intensity[st == 1].mean()) if burning_count > 0 else 0.0
        max_int = float(f.fire_intensity[st == 1].max()) if burning_count > 0 else 0.0

        active_risk = (
            self.last_priority_map
            if burning_count > 0
            else np.clip(0.5 * self.risk_model.vulnerability + 0.5 * self.risk_model.ignition_norm, 0.0, 1.0)
        )

        payload: dict[str, Any] = {
            "mode": self.mode,
            "scenario_id": self.scenario_id,
            "strategy": self.strategy,
            "seed": self.seed,
            "step": self.engine.step_count,
            "time_min": self.engine.step_count * 10,
            "horizon_steps": HORIZON_STEPS,
            "contained": self.engine.contained,
            "contained_step": self.engine.contained_step,
            "step_compute_ms": self.last_step_ms,
            "weather": self.current_weather().to_dict(),
            "overrides": self.overrides.to_dict(),
            "ignitions": [list(p) for p in self.engine.ignitions],
            "fire_state": st.ravel().tolist(),
            "fire_intensity": np.round(f.fire_intensity, 2).ravel().tolist(),
            "fuel_availability": np.round(f.fuel_availability, 2).ravel().tolist(),
            "moisture": np.round(f.moisture, 1).ravel().tolist(),
            "temperature": np.round(f.temperature, 1).ravel().tolist(),
            "wind_exposure": np.round(f.wind_exposure, 2).ravel().tolist(),
            "spread_risk": np.round(self.last_spread_prob, 2).ravel().tolist(),
            "priority_risk": np.round(self.last_priority_map, 2).ravel().tolist(),
            "units": [u.to_dict() for u in self.units],
            "metrics": {
                "burned_ha": round(total_affected * CELL_AREA_HA, 2),
                "burned_km2": round(total_affected * CELL_AREA_KM2, 3),
                "burning_cells": burning_count,
                "burned_cells": burned_only,
                "unburned_cells": int((st == 0).sum()),
                "firebreak_cells": int((st == 3).sum()),
                "assets_burned": assets_burned,
                "units_deployed": len(self.units),
                "units_available": int(sum(1 for u in self.units if u.available)),
                "units_assigned": int(sum(1 for u in self.units if u.target is not None and u.mode in ("fight", "break"))),
                "units_busy": int(sum(1 for u in self.units if u.operational_status in ("operating", "travelling"))),
                "completed_assignments": int(sum(u.completed_tasks for u in self.units)),
                "charges_used": int(sum(u.charges_used for u in self.units)),
                "charges_remaining": int(sum(u.charges for u in self.units)),
                "travel_km": round(sum(u.distance_cells for u in self.units) * 0.1, 2),
                "mean_fuel_availability": round(float(f.fuel_availability.mean()), 3),
                "mean_intensity": round(mean_int, 3),
                "max_intensity": round(max_int, 3),
            },
            "risk_distribution": self.risk_model.risk_distribution(active_risk, f.flammable),
            "history": self.engine.history,
            "saved_runs": self.saved_runs,
        }

        if include_static:
            payload["static"] = {
                "grid_size": GRID_SIZE,
                "cell_size_m": 100,
                "depot": list(BASE_DEPOT),
                "elevation": np.round(f.elevation, 1).ravel().tolist(),
                "slope": np.round(f.slope, 1).ravel().tolist(),
                "veg_type": f.veg_type.ravel().tolist(),
                "vegetation_density": np.round(f.vegetation_density, 3).ravel().tolist(),
                "asset": f.asset.ravel().tolist(),
                "dist_road_m": np.round(f.dist_road_m, 0).ravel().tolist(),
                "ignition_risk": np.round(self.risk_model.ignition_norm, 3).ravel().tolist(),
                "vulnerability": np.round(self.risk_model.vulnerability, 3).ravel().tolist(),
                "model_info": self.risk_model.metadata(),
                "cleaning_report": self.timeline.load_cleaning_report(),
                "scenarios": self.timeline.list_scenarios(),
            }
        return payload
