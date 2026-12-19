"""Stages 5 & 6: Autonomous firefighting agents and baseline / risk-aware resource optimisation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.ndimage import maximum_filter, uniform_filter
from scipy.optimize import linear_sum_assignment

from backend.core.config import BASE_DEPOT, GRID_SIZE, STATE_BURNING, STATE_FIREBREAK, STATE_UNBURNED
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.risk_model import FireRiskModel

UNIT_SPECS: dict[str, dict[str, Any]] = {
    "engine": {"label": "Fire Engine", "speed": 3, "capacity": 6, "cooldown": 2, "ground": True},
    "crew": {"label": "Hand Crew", "speed": 2, "capacity": 4, "cooldown": 3, "ground": True},
    "heli": {"label": "Helicopter", "speed": 7, "capacity": 4, "cooldown": 3, "ground": False},
}

DEFAULT_FLEET: list[str] = ["engine", "engine", "engine", "crew", "crew", "heli"]
DETECTION_DELAY_STEPS: int = 3
REPLAN_INTERVAL_STEPS: int = 2


@dataclass
class FireUnit:
    """Single autonomous firefighting unit with constraints and telemetry."""
    id: int
    name: str
    kind: str
    y: int
    x: int
    speed: int
    capacity: int
    charges: int
    cooldown_steps: int
    cooldown: int
    ground: bool
    target: tuple[int, int] | None = None
    mode: str = "idle"
    acted: bool = False
    distance_cells: float = 0.0
    charges_used: int = 0
    cells_extinguished: int = 0
    lines_cleared: int = 0
    completed_tasks: int = 0
    travelling: bool = False

    @property
    def available(self) -> bool:
        return self.cooldown == 0 and self.charges > 0

    @property
    def operational_status(self) -> str:
        if self.acted:
            return "operating"
        if self.charges <= 0 or self.cooldown > 0:
            return "unavailable"
        if self.travelling:
            return "travelling"
        if self.target is not None and self.mode in ("fight", "break"):
            return "assigned"
        return "available"

    def tick(self) -> None:
        self.acted = False
        if self.cooldown > 0:
            self.cooldown -= 1
        # Automatic depot refill & turnaround cooldown
        if max(abs(self.y - BASE_DEPOT[0]), abs(self.x - BASE_DEPOT[1])) <= 1 and self.charges < self.capacity:
            self.charges = self.capacity
            self.cooldown = max(self.cooldown, 2)
            self.mode = "refill"

    def move(self, engine: FireSimulationEngine) -> None:
        self.travelling = False
        if self.target is None:
            return
        st = engine.forest.fire_state
        for _ in range(self.speed):
            if (self.y, self.x) == self.target:
                break
            best: tuple[int, int, float] | None = None
            best_d = float(np.hypot(self.target[0] - self.y, self.target[1] - self.x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    ny, nx = self.y + dy, self.x + dx
                    if not (0 <= ny < GRID_SIZE and 0 <= nx < GRID_SIZE):
                        continue
                    if self.ground and st[ny, nx] == STATE_BURNING:
                        continue
                    d = float(np.hypot(self.target[0] - ny, self.target[1] - nx))
                    if d < best_d - 1e-9:
                        best_d = d
                        best = (ny, nx, float(np.hypot(dy, dx)))
            if best is None:
                break
            self.y, self.x = best[0], best[1]
            self.distance_cells += best[2]
            self.travelling = True

    def act(self, engine: FireSimulationEngine, wx: WeatherPoint) -> None:
        if not self.available:
            return
        y, x = self.y, self.x
        ok = False
        if self.kind == "engine":
            n_ext = engine.extinguish(y, x, radius=2, max_cells=4)
            if n_ext > 0:
                engine.wet(y, x, radius=2, factor=0.35, duration=6)
                self.cells_extinguished += n_ext
                ok = True
        elif self.kind == "heli":
            n_ext = engine.extinguish(y, x, radius=2, max_cells=8)
            if n_ext > 0:
                engine.wet(y, x, radius=3, factor=0.15, duration=10)
                self.cells_extinguished += n_ext
                ok = True
        else:  # crew constructs perpendicular firebreak
            trigger = (
                engine.near_burning(y, x, radius=3)
                if self.mode == "fight"
                else (self.target is not None and (y, x) == self.target)
            )
            if trigger:
                th = np.deg2rad(wx.to_deg)
                vertical = abs(np.sin(th)) > abs(np.cos(th))
                n_clr = engine.clear_line(y, x, vertical=vertical, half=4)
                if n_clr > 0:
                    self.lines_cleared += n_clr
                ok = True
                if self.mode == "break":
                    self.target = None

        if ok:
            self.charges -= 1
            self.charges_used += 1
            self.completed_tasks += 1
            self.cooldown = self.cooldown_steps
            self.acted = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "y": self.y,
            "x": self.x,
            "speed": self.speed,
            "capacity": self.capacity,
            "charges": self.charges,
            "cooldown": self.cooldown,
            "available": self.available,
            "status": self.operational_status,
            "mode": self.mode,
            "acted": self.acted,
            "travelling": self.travelling,
            "target": list(self.target) if self.target is not None else None,
            "distance_km": round(self.distance_cells * 0.1, 2),
            "charges_used": self.charges_used,
            "completed_tasks": self.completed_tasks,
            "cells_extinguished": self.cells_extinguished,
            "lines_cleared": self.lines_cleared,
            "movement_model": "simplified straight-line grid movement (not road-constrained)",
        }


def create_fleet(fleet_kinds: list[str] | None = None) -> list[FireUnit]:
    kinds = fleet_kinds or DEFAULT_FLEET
    counts: dict[str, int] = {}
    units: list[FireUnit] = []
    for i, kind in enumerate(kinds):
        spec = UNIT_SPECS[kind]
        counts[kind] = counts.get(kind, 0) + 1
        prefix = {"engine": "Engine", "crew": "Crew", "heli": "Heli"}[kind]
        units.append(
            FireUnit(
                id=i,
                name=f"{prefix}-{counts[kind]}",
                kind=kind,
                y=BASE_DEPOT[0],
                x=BASE_DEPOT[1],
                speed=int(spec["speed"]),
                capacity=int(spec["capacity"]),
                charges=int(spec["capacity"]),
                cooldown_steps=int(spec["cooldown"]),
                cooldown=0,
                ground=bool(spec["ground"]),
            )
        )
    return units


def _pick_top(score: np.ndarray, k: int, sep: int) -> list[tuple[int, int]]:
    s = score.copy()
    out: list[tuple[int, int]] = []
    for _ in range(k):
        idx = int(np.argmax(s))
        if float(s.flat[idx]) <= 0.0:
            break
        y, x = divmod(idx, GRID_SIZE)
        out.append((y, x))
        s[max(0, y - sep) : min(GRID_SIZE, y + sep + 1), max(0, x - sep) : min(GRID_SIZE, x + sep + 1)] = 0.0
    return out


def plan_baseline(
    engine: FireSimulationEngine,
    units: list[FireUnit],
    wx: WeatherPoint,
    t: int,
    risk_model: FireRiskModel,
) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Baseline: every unit independently targets the nearest active burning cell."""
    burning = np.argwhere(engine.forest.fire_state == STATE_BURNING)
    for u in units:
        if u.charges <= 0 or len(burning) == 0:
            u.target = BASE_DEPOT
            u.mode = "refill" if u.charges <= 0 else "idle"
        else:
            dists = np.hypot(burning[:, 0] - u.y, burning[:, 1] - u.x)
            nearest = burning[int(np.argmin(dists))]
            u.target = (int(nearest[0]), int(nearest[1]))
            u.mode = "fight"
    return None, None


def plan_assign_only(
    engine: FireSimulationEngine,
    units: list[FireUnit],
    wx: WeatherPoint,
    t: int,
    risk_model: FireRiskModel,
) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Ablation: de-conflicted nearest-fire Hungarian assignment (no forecast / vulnerability / firebreaks)."""
    targets = _pick_top((engine.forest.fire_state == STATE_BURNING).astype(np.float32), 12, 2)
    for u in units:
        u.target = BASE_DEPOT
        u.mode = "refill" if u.charges <= 0 else "idle"
    active = [u for u in units if u.charges > 0]
    if not targets or not active:
        return None, None
    cost = np.array([[np.hypot(ty - u.y, tx - u.x) / u.speed for (ty, tx) in targets] for u in active])
    rows, cols = linear_sum_assignment(cost)
    assigned = set()
    for r, c in zip(rows, cols):
        active[r].target = targets[c]
        active[r].mode = "fight"
        assigned.add(r)
    leftover = [u for i, u in enumerate(active) if i not in assigned]
    if leftover:
        plan_baseline(engine, leftover, wx, t, risk_model)
    return None, None


def plan_optimised(
    engine: FireSimulationEngine,
    units: list[FireUnit],
    wx: WeatherPoint,
    t: int,
    risk_model: FireRiskModel,
) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Optimised risk-aware allocation using live Monte Carlo spread forecast, AI vulnerability,
    settlement weighting, crew firebreak anticipation, and Hungarian de-confliction."""
    st = engine.forest.fire_state
    burning = st == STATE_BURNING
    if not burning.any():
        for u in units:
            u.target = BASE_DEPOT
            u.mode = "idle"
        return None, None

    spread_prob, eta, priority_map = risk_model.forecast_spread(engine, wx, num_rollouts=4, horizon_steps=12, seed=t)
    unburned = st == STATE_UNBURNED
    value = (0.3 + risk_model.vulnerability) * (1.0 + 4.0 * engine.forest.asset)
    expected_loss = spread_prob * value * unburned

    threat = uniform_filter(expected_loss, size=7, mode="constant") * 49.0
    fire_targets = _pick_top(np.where(burning, threat, 0.0), 10, 2)

    blocked = maximum_filter(st == STATE_FIREBREAK, size=9)
    site_score = np.where(
        unburned & (spread_prob > 0.30) & (eta >= 3.0) & (~blocked) & engine.forest.flammable,
        uniform_filter(expected_loss, size=9, mode="constant") * 81.0 * spread_prob,
        0.0,
    )
    break_targets = _pick_top(site_score, 6, 6)
    all_cols = [("f", pos) for pos in fire_targets] + [("b", pos) for pos in break_targets]

    active = [u for u in units if u.charges > 0]
    for u in units:
        if u.charges <= 0:
            u.target = BASE_DEPOT
            u.mode = "refill"

    if not active or not all_cols:
        plan_baseline(engine, active, wx, t, risk_model)
        return spread_prob, priority_map

    utility = np.zeros((len(active), len(all_cols)), dtype=np.float32)
    for i, u in enumerate(active):
        for j, (kind, (ty, tx)) in enumerate(all_cols):
            travel_t = float(np.ceil(np.hypot(ty - u.y, tx - u.x) / u.speed))
            if kind == "f" and u.kind != "crew":
                utility[i, j] = float(threat[ty, tx]) / (1.0 + 0.5 * travel_t)
            elif kind == "b" and u.kind == "crew" and (travel_t + 1.0 <= eta[ty, tx]):
                utility[i, j] = float(site_score[ty, tx]) / (1.0 + 0.3 * travel_t)

    rows, cols = linear_sum_assignment(-utility)
    assigned = set()
    for r, c in zip(rows, cols):
        if utility[r, c] > 0.0:
            kind, pos = all_cols[c]
            active[r].target = pos
            active[r].mode = "break" if kind == "b" else "fight"
            assigned.add(r)

    leftover = [u for i, u in enumerate(active) if i not in assigned]
    if leftover:
        plan_baseline(engine, leftover, wx, t, risk_model)

    return spread_prob, priority_map
