"""Stage 3: Physics-inspired stochastic cellular automaton wildfire engine."""
from __future__ import annotations

from typing import Any

import numpy as np

from backend.core.config import (
    CELL_AREA_HA,
    CELL_AREA_KM2,
    CELL_SIZE_M,
    GRID_SIZE,
    STATE_BURNED,
    STATE_BURNING,
    STATE_FIREBREAK,
    STATE_UNBURNED,
)
from backend.core.environment import WeatherPoint
from backend.core.forest import VirtualForest

# 8-neighbour offsets (dy, dx); y increases southward, x increases eastward
DIRS: list[tuple[int, int]] = [
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1),           (0, 1),
    (1, -1),  (1, 0),  (1, 1),
]

# Physically motivated CA spread constants
P0: float = 0.30     # baseline ignition probability per 10-min step
KW: float = 0.13     # wind alignment exponent scaling
KS: float = 3.0      # uphill slope exponent scaling
MEXT: float = 40.0   # fuel moisture of extinction (%)
MAX_WIND_FACTOR: float = 4.5
MIN_WIND_FACTOR: float = 0.15


def _shift(a: np.ndarray, dy: int, dx: int, fill: float | bool = 0) -> np.ndarray:
    """Shift a 2D array by (dy, dx) without wraparound."""
    out = np.full_like(a, fill)
    out[
        max(dy, 0) : GRID_SIZE + min(dy, 0),
        max(dx, 0) : GRID_SIZE + min(dx, 0),
    ] = a[
        max(-dy, 0) : GRID_SIZE + min(-dy, 0),
        max(-dx, 0) : GRID_SIZE + min(-dx, 0),
    ]
    return out


class FireSimulationEngine:
    """Dynamic cellular automaton wildfire simulator operating on a VirtualForest."""

    def __init__(self, forest: VirtualForest, seed: int = 0) -> None:
        self.forest = forest
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)

        shape = (GRID_SIZE, GRID_SIZE)
        self.timer = np.zeros(shape, dtype=np.int16)
        self.wet_t = np.zeros(shape, dtype=np.int16)
        self.wet_f = np.ones(shape, dtype=np.float32)

        # Precompute directional slope amplification / distance attenuation
        self._slope_factors: list[np.ndarray] = []
        elev = self.forest.elevation
        for dy, dx in DIRS:
            dist = float(np.hypot(dy, dx))
            dz = elev - _shift(elev, dy, dx, 0.0)
            dz[np.abs(dz) > 5000.0] = 0.0
            tan_phi = np.clip(dz / (dist * CELL_SIZE_M), -0.7, 0.7)
            self._slope_factors.append((np.exp(KS * tan_phi) / dist).astype(np.float32))

        self.step_count: int = 0
        self.contained: bool = False
        self.contained_step: int | None = None
        self.ignitions: list[tuple[int, int]] = []
        self.history: list[dict[str, Any]] = []
        self.initial_total_fuel: float = float(self.forest.base_fuel.sum())
        self.fuel_consumed: float = 0.0

    def ignite(self, cells: list[tuple[int, int]]) -> list[tuple[int, int]]:
        """Ignite specified (y, x) flammable cells and compute initial intensity."""
        started: list[tuple[int, int]] = []
        for y, x in cells:
            if not (0 <= y < GRID_SIZE and 0 <= x < GRID_SIZE):
                continue
            if self.forest.flammable[y, x] and self.forest.fire_state[y, x] == STATE_UNBURNED:
                self.forest.fire_state[y, x] = STATE_BURNING
                self.timer[y, x] = max(1, int(self.forest.burn_duration[y, x]))
                self.forest.fire_intensity[y, x] = float(
                    np.clip(0.45 + 0.55 * self.forest.fuel_availability[y, x], 0.25, 1.0)
                )
                self.ignitions.append((int(y), int(x)))
                started.append((int(y), int(x)))
        if started:
            self.contained = False
            self.contained_step = None
        return started

    def clone(self, seed: int) -> "FireSimulationEngine":
        """Fast clone for Monte Carlo look-ahead forecasts."""
        c = FireSimulationEngine.__new__(FireSimulationEngine)
        c.forest = self.forest.clone()
        c.seed = int(seed)
        c.rng = np.random.default_rng(c.seed)
        c.timer = self.timer.copy()
        c.wet_t = self.wet_t.copy()
        c.wet_f = self.wet_f.copy()
        c._slope_factors = self._slope_factors
        c.step_count = self.step_count
        c.contained = self.contained
        c.contained_step = self.contained_step
        c.ignitions = list(self.ignitions)
        c.history = []
        c.initial_total_fuel = self.initial_total_fuel
        c.fuel_consumed = self.fuel_consumed
        return c

    def _compute_intensity(self, wx: WeatherPoint, burning_mask: np.ndarray) -> np.ndarray:
        """Compute normalized fire intensity [0, 1] for active burning cells using
        local lapse-adjusted temperature, moisture, wind exposure, and fuel load."""
        f = self.forest
        dur = np.maximum(f.burn_duration.astype(np.float32), 1.0)
        progress = 1.0 - np.clip(self.timer.astype(np.float32) / dur, 0.0, 1.0)
        burn_curve = np.where(progress < 0.35, 0.65 + progress, 1.0 - 0.55 * (progress - 0.35) / 0.65)
        temp_factor = np.clip(1.0 - 0.012 * (f.temperature - 25.0), 0.65, 1.25)
        eff_m = f.moisture * (0.7 + 0.6 * wx.humidity_pct / 60.0) * temp_factor
        dryness = np.clip(1.0 - eff_m / MEXT, 0.15, 1.0)
        wind_boost = np.clip(0.85 + 0.045 * wx.speed_ms * f.wind_exposure, 0.8, 1.35)
        fuel_boost = np.clip(0.45 + 0.85 * f.base_fuel, 0.35, 1.25)
        raw = burn_curve * dryness * wind_boost * fuel_boost
        return np.where(burning_mask, np.clip(raw, 0.18, 1.0), 0.0).astype(np.float32)

    def step(self, wx: WeatherPoint, record_history: bool = True) -> dict[str, Any]:
        """Advance wildfire propagation by one 10-minute interval."""
        f = self.forest
        # 1. Update cell environmental fields (temperature lapse, moisture offset, wind exposure)
        f.apply_environment(
            temp_c=wx.temp_c,
            humidity_pct=wx.humidity_pct,
            wind_speed_ms=wx.speed_ms,
            wind_to_deg=wx.to_deg,
            moisture_offset_pct=wx.moisture_offset_pct,
        )

        st = f.fire_state
        burning = st == STATE_BURNING

        # 2. Decay retardant/wetting suppression effect
        self.wet_t = np.maximum(self.wet_t - 1, 0)
        wet_factor = np.where(self.wet_t > 0, self.wet_f, 1.0)

        # 3. Compute effective fuel moisture (using local lapse-adjusted f.temperature) & fuel availability factor
        temp_factor = np.clip(1.0 - 0.012 * (f.temperature - 25.0), 0.65, 1.25)
        eff_moist = f.moisture * (0.7 + 0.6 * wx.humidity_pct / 60.0) * temp_factor
        fm = np.clip(1.0 - eff_moist / MEXT, 0.0, 1.0)
        unburned = st == STATE_UNBURNED
        fuel_ratio = np.where(f.base_fuel > 0.0, f.fuel_availability / np.maximum(f.base_fuel, 1e-5), 0.0)
        fuel_factor = np.clip((0.35 + 0.65 * f.vegetation_density) * fuel_ratio, 0.0, 1.0)
        base = P0 * f.flammability * fuel_factor * fm * wet_factor * unburned

        # 4. Accumulate independent ignition survival probabilities from 8 neighbours
        theta = np.deg2rad(wx.to_deg)
        ex, ny = float(np.sin(theta)), float(np.cos(theta))
        keep_prob = np.ones(st.shape, dtype=np.float32)
        src_heat = np.where(burning, np.clip(0.70 + 0.50 * f.fire_intensity, 0.55, 1.20), 0.0).astype(np.float32)

        for i, (dy, dx) in enumerate(DIRS):
            src_burning = _shift(burning, dy, dx, False)
            if not src_burning.any():
                continue
            dist = float(np.hypot(dy, dx))
            cos_theta = (dx * ex - dy * ny) / dist
            local_wind = wx.speed_ms * (0.65 + 0.35 * f.wind_exposure)
            fw = np.clip(np.exp(KW * local_wind * cos_theta), MIN_WIND_FACTOR, MAX_WIND_FACTOR)
            heat = _shift(src_heat, dy, dx, 0.0)
            p_ign = np.minimum(base * fw * heat * self._slope_factors[i], 0.95)
            keep_prob *= np.where(src_burning, 1.0 - p_ign, 1.0)

        newly_ignited = (self.rng.random(st.shape, dtype=np.float32) > keep_prob) & unburned

        # 5. Burn down timers, deplete fuel availability, track consumed fuel, transition states
        dur = np.maximum(f.burn_duration.astype(np.float32), 1.0)
        step_burn = np.where(burning, np.minimum(f.fuel_availability, f.base_fuel / dur), 0.0)
        self.fuel_consumed += float(step_burn.sum())
        f.fuel_availability = np.maximum(0.0, f.fuel_availability - step_burn).astype(np.float32)

        self.timer[burning] -= 1
        extinguished = burning & (self.timer <= 0)
        st[extinguished] = STATE_BURNED
        self.fuel_consumed += float(f.fuel_availability[extinguished].sum())
        f.fuel_availability[extinguished] = 0.0

        st[newly_ignited] = STATE_BURNING
        self.timer[newly_ignited] = np.maximum(1, f.burn_duration[newly_ignited])

        # 6. Refresh fire intensity across all active burning cells
        active = st == STATE_BURNING
        f.fire_intensity = self._compute_intensity(wx, active)

        self.step_count += 1
        burning_count = int(active.sum())
        burned_only_count = int((st == STATE_BURNED).sum())
        total_affected = burning_count + burned_only_count
        firebreak_count = int((st == STATE_FIREBREAK).sum())
        assets_burned = int(((active | (st == STATE_BURNED)) & (f.asset > 0)).sum())
        mean_int = float(f.fire_intensity[active].mean()) if burning_count > 0 else 0.0
        max_int = float(f.fire_intensity[active].max()) if burning_count > 0 else 0.0

        # Quantitative perimeter, spread distance, direction, and ROS metrics
        affected_mask = active | (st == STATE_BURNED)
        if total_affected > 0:
            perim_edges = 0
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nbr_aff = _shift(affected_mask, dy, dx, False)
                perim_edges += int((affected_mask & ~nbr_aff).sum())
            fire_perimeter_m = float(perim_edges * CELL_SIZE_M)
            fire_perimeter_cells = int(
                (
                    affected_mask
                    & (
                        ~_shift(affected_mask, -1, 0, False)
                        | ~_shift(affected_mask, 1, 0, False)
                        | ~_shift(affected_mask, 0, -1, False)
                        | ~_shift(affected_mask, 0, 1, False)
                    )
                ).sum()
            )
            ay, ax = np.where(affected_mask)
            if self.ignitions:
                iy0 = float(np.mean([p[0] for p in self.ignitions]))
                ix0 = float(np.mean([p[1] for p in self.ignitions]))
                dists_m = np.hypot(ay - iy0, ax - ix0) * float(CELL_SIZE_M)
                max_spread_distance_m = float(dists_m.max())
                cdy = float(ay.mean()) - iy0
                cdx = float(ax.mean()) - ix0
                if np.hypot(cdy, cdx) > 1e-6:
                    spread_direction_deg: float | None = float(np.degrees(np.arctan2(cdx, -cdy)) % 360.0)
                else:
                    spread_direction_deg = None
            else:
                max_spread_distance_m = 0.0
                spread_direction_deg = None
        else:
            fire_perimeter_m = 0.0
            fire_perimeter_cells = 0
            max_spread_distance_m = 0.0
            spread_direction_deg = None

        elapsed_min = self.step_count * 10
        estimated_ros_m_per_min = (max_spread_distance_m / elapsed_min) if elapsed_min > 0 else 0.0

        if burning_count == 0 and len(self.ignitions) > 0 and not self.contained:
            self.contained = True
            self.contained_step = self.step_count

        stats = {
            "step": self.step_count,
            "time_min": elapsed_min,
            "burning_cells": burning_count,
            "burned_cells": burned_only_count,
            "total_affected_cells": total_affected,
            "burned_ha": round(total_affected * CELL_AREA_HA, 2),
            "burned_km2": round(total_affected * CELL_AREA_KM2, 4),
            "fire_perimeter_cells": fire_perimeter_cells,
            "fire_perimeter_m": round(fire_perimeter_m, 1),
            "max_spread_distance_m": round(max_spread_distance_m, 1),
            "spread_direction_deg": round(spread_direction_deg, 1) if spread_direction_deg is not None else None,
            "estimated_ros_m_per_min": round(estimated_ros_m_per_min, 2),
            "new_ignitions": int(newly_ignited.sum()),
            "firebreak_cells": firebreak_count,
            "assets_burned": assets_burned,
            "mean_intensity": round(mean_int, 3),
            "max_intensity": round(max_int, 3),
            "fuel_consumed": round(self.fuel_consumed, 3),
            "fuel_remaining": round(float(f.fuel_availability.sum()), 3),
            "contained": self.contained,
            "contained_step": self.contained_step,
            "weather": wx.to_dict(),
        }
        if record_history:
            self.history.append(stats)
        return stats

    # --- Suppression primitives used by firefighting units ---

    def extinguish(self, y: int, x: int, radius: int, max_cells: int) -> int:
        """Extinguish up to `max_cells` burning cells within Chebyshev radius."""
        y0, y1 = max(0, y - radius), min(GRID_SIZE, y + radius + 1)
        x0, x1 = max(0, x - radius), min(GRID_SIZE, x + radius + 1)
        sub = self.forest.fire_state[y0:y1, x0:x1]
        idx = np.argwhere(sub == STATE_BURNING)
        if len(idx) == 0:
            return 0
        dist = np.abs(idx - np.array([y - y0, x - x0])).max(axis=1)
        chosen = idx[np.argsort(dist)][:max_cells]
        for dy_l, dx_l in chosen:
            cy, cx = y0 + int(dy_l), x0 + int(dx_l)
            self.forest.fire_state[cy, cx] = STATE_BURNED
            self.forest.fire_intensity[cy, cx] = 0.0
            self.timer[cy, cx] = 0
        return len(chosen)

    def wet(self, y: int, x: int, radius: int, factor: float, duration: int) -> int:
        """Apply water/retardant reducing ignition probability on unburned cells."""
        y0, y1 = max(0, y - radius), min(GRID_SIZE, y + radius + 1)
        x0, x1 = max(0, x - radius), min(GRID_SIZE, x + radius + 1)
        mask = self.forest.fire_state[y0:y1, x0:x1] == STATE_UNBURNED
        self.wet_t[y0:y1, x0:x1][mask] = duration
        self.wet_f[y0:y1, x0:x1][mask] = factor
        return int(mask.sum())

    def clear_line(self, y: int, x: int, vertical: bool, half: int = 4) -> int:
        """Construct a firebreak line perpendicular to wind direction."""
        cleared = 0
        for k in range(-half, half + 1):
            yy, xx = (y + k, x) if vertical else (y, x + k)
            if 0 <= yy < GRID_SIZE and 0 <= xx < GRID_SIZE:
                if self.forest.fire_state[yy, xx] == STATE_UNBURNED:
                    self.forest.fire_state[yy, xx] = STATE_FIREBREAK
                    self.forest.fuel_availability[yy, xx] = 0.0
                    cleared += 1
        return cleared

    def near_burning(self, y: int, x: int, radius: int) -> bool:
        y0, y1 = max(0, y - radius), min(GRID_SIZE, y + radius + 1)
        x0, x1 = max(0, x - radius), min(GRID_SIZE, x + radius + 1)
        return bool((self.forest.fire_state[y0:y1, x0:x1] == STATE_BURNING).any())
