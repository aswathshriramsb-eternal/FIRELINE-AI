"""Virtual Forest representation for the 64x64 (6.4 km x 6.4 km) wildfire digital twin.

Each of the 4,096 cells explicitly stores:
- elevation (m)
- slope (deg) and aspect (deg)
- vegetation_density (0..1)
- fuel_availability (0..1)
- moisture (%)
- temperature (°C)
- wind_exposure (dimensionless terrain/aspect exposure factor)
- fire_state (0=unburned, 1=burning, 2=burned, 3=firebreak)
- fire_intensity (0..1)

Plus geospatial context layers:
- veg_type (0..5)
- asset (0/1 settlement indicator)
- dist_road_m (m)
- tpi (Topographic Position Index, m)
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from backend.core.config import (
    AREA_KM,
    BASE_DEPOT,
    CELL_AREA_KM2,
    CELL_SIZE_M,
    DATA_CLEAN_DIR,
    GRID_SIZE,
    STATE_BURNED,
    STATE_BURNING,
    STATE_FIREBREAK,
    STATE_NAMES,
    STATE_UNBURNED,
    TEMP_LAPSE_C_PER_M,
    TOTAL_CELLS,
    VEG_BASE_LOAD,
    VEG_BURN_STEPS,
    VEG_FLAMMABILITY,
    VEG_NAMES,
)


@dataclass(frozen=True)
class CellSnapshot:
    """Typed view of a single virtual forest cell."""
    cell_id: int
    cell_code: str
    y: int
    x: int
    elevation: float
    slope: float
    aspect_deg: float
    tpi: float
    veg_type: int
    veg_name: str
    vegetation_density: float
    fuel_availability: float
    fuel_load: float
    moisture: float
    temperature: float
    wind_exposure: float
    fire_state: int
    fire_state_name: str
    fire_intensity: float
    dist_road_m: float
    is_asset: bool
    data_source: str = "synthetic-demo"


class VirtualForest:
    """Vectorized 64x64 virtual forest digital twin."""

    def __init__(
        self,
        elevation: np.ndarray,
        veg_type: np.ndarray,
        vegetation_density: np.ndarray,
        moisture: np.ndarray,
        asset: np.ndarray,
        dist_road_m: np.ndarray,
        ignitions_hist: np.ndarray | None = None,
    ) -> None:
        shape = (GRID_SIZE, GRID_SIZE)
        for name, arr in [
            ("elevation", elevation),
            ("veg_type", veg_type),
            ("vegetation_density", vegetation_density),
            ("moisture", moisture),
            ("asset", asset),
            ("dist_road_m", dist_road_m),
        ]:
            if arr.shape != shape:
                raise ValueError(f"{name} must have shape {shape}, got {arr.shape}")

        # Static geospatial properties
        self.elevation = np.asarray(elevation, dtype=np.float32).copy()
        self.veg_type = np.asarray(veg_type, dtype=np.int8).copy()
        self.vegetation_density = np.clip(np.asarray(vegetation_density, dtype=np.float32), 0.0, 1.0).copy()
        self.asset = (np.asarray(asset) > 0).astype(np.int8).copy()
        self.dist_road_m = np.maximum(np.asarray(dist_road_m, dtype=np.float32), 0.0).copy()
        self.ignitions_hist = (
            np.asarray(ignitions_hist, dtype=np.float32).copy()
            if ignitions_hist is not None
            else np.zeros(shape, dtype=np.float32)
        )

        # Derived terrain geometry
        self._gy, self._gx = np.gradient(self.elevation, float(CELL_SIZE_M))
        self.slope = np.degrees(np.arctan(np.hypot(self._gx, self._gy))).astype(np.float32)
        # Aspect bearing (0=N, 90=E, 180=S, 270=W) of steepest downhill direction
        self.aspect_deg = (np.degrees(np.arctan2(-self._gx, self._gy)) % 360.0).astype(np.float32)
        self.tpi = (self.elevation - gaussian_filter(self.elevation, sigma=3.0)).astype(np.float32)
        self._mean_elev = float(self.elevation.mean())

        # Derived fuel & flammability properties
        self.flammable = (self.veg_type > 0)
        self.flammability = VEG_FLAMMABILITY[self.veg_type].astype(np.float32)
        self.base_fuel = (VEG_BASE_LOAD[self.veg_type] * self.vegetation_density).astype(np.float32)
        self.burn_duration = np.ceil(
            VEG_BURN_STEPS[self.veg_type] * (0.6 + 0.8 * self.vegetation_density)
        ).astype(np.int16)

        # Dynamic per-cell state variables (all 9 required attributes)
        self.base_moisture = np.clip(np.asarray(moisture, dtype=np.float32), 0.0, 60.0).copy()
        self.moisture = self.base_moisture.copy()
        self.fuel_availability = self.base_fuel.copy()
        self.temperature = np.full(shape, 25.0, dtype=np.float32)
        self.wind_exposure = np.ones(shape, dtype=np.float32)
        self.fire_state = np.full(shape, STATE_UNBURNED, dtype=np.int8)
        self.fire_intensity = np.zeros(shape, dtype=np.float32)

        # Internal ambient weather state snapshot
        self.ambient_temp_c: float = 25.0
        self.ambient_humidity_pct: float = 40.0
        self.wind_speed_ms: float = 0.0
        self.wind_to_deg: float = 0.0

        # Initialize temperature and wind exposure with calm baseline
        self.apply_environment(temp_c=25.0, humidity_pct=40.0, wind_speed_ms=0.0, wind_to_deg=0.0)

    @classmethod
    def from_clean_grid(cls, grid_path: Path | str | None = None) -> "VirtualForest":
        """Load the cleaned 64x64 grid produced by pipeline.py."""
        path = Path(grid_path) if grid_path else DATA_CLEAN_DIR / "grid.npz"
        if not path.exists():
            raise FileNotFoundError(f"Clean grid file not found: {path}")
        g = np.load(path)
        return cls(
            elevation=g["elevation"],
            veg_type=g["veg_type"],
            vegetation_density=g["veg_density"],
            moisture=g["moisture"],
            asset=g["asset"],
            dist_road_m=g["f_dist_road"] if "f_dist_road" in g else np.zeros((GRID_SIZE, GRID_SIZE)),
            ignitions_hist=g["ignitions"] if "ignitions" in g else None,
        )

    def apply_environment(
        self,
        temp_c: float,
        humidity_pct: float,
        wind_speed_ms: float,
        wind_to_deg: float,
        moisture_offset_pct: float = 0.0,
    ) -> None:
        """Update per-cell temperature, moisture (effective), and wind exposure from ambient conditions.

        - temperature: ambient temp adjusted by terrain elevation lapse rate (-6.5 °C / 1000 m)
        - moisture: base cell moisture adjusted by atmospheric offset & clamped to [0, 60] %
        - wind_exposure: combines normalized TPI (ridges exposed, valleys sheltered) and
          windward slope alignment relative to wind bearing (`wind_to_deg`).
        """
        self.ambient_temp_c = float(temp_c)
        self.ambient_humidity_pct = float(humidity_pct)
        self.wind_speed_ms = float(max(0.0, wind_speed_ms))
        self.wind_to_deg = float(wind_to_deg % 360.0)

        # Elevation lapse-rate temperature field
        self.temperature = (
            self.ambient_temp_c - TEMP_LAPSE_C_PER_M * (self.elevation - self._mean_elev)
        ).astype(np.float32)

        # Moisture field reflecting scenario-wide moisture shift if applied
        self.moisture = np.clip(self.base_moisture + float(moisture_offset_pct), 0.0, 60.0).astype(np.float32)

        # Wind exposure: TPI ridge boost + windward face alignment (unit direction wind blows FROM)
        tpi_std = float(self.tpi.std()) or 1.0
        tpi_norm = np.clip(self.tpi / (2.5 * tpi_std), -1.0, 1.0)
        wind_from_rad = np.deg2rad((self.wind_to_deg + 180.0) % 360.0)
        wf_e = float(np.sin(wind_from_rad))
        wf_n = float(np.cos(wind_from_rad))

        # Aspect vector (normal downhill direction in east-north plane)
        asp_rad = np.deg2rad(self.aspect_deg)
        slope_norm = np.clip(self.slope / 20.0, 0.0, 1.0)
        windward = (np.sin(asp_rad) * wf_e + np.cos(asp_rad) * wf_n) * slope_norm

        speed_scale = float(np.clip(self.wind_speed_ms / 8.0, 0.0, 1.5))
        exposure = 1.0 + 0.25 * tpi_norm + 0.25 * windward * (0.4 + 0.6 * speed_scale)
        self.wind_exposure = np.clip(exposure, 0.35, 1.55).astype(np.float32)

    def reset_dynamic_state(self) -> None:
        """Reset fire states, intensities, and fuel back to pristine unburned conditions."""
        self.fuel_availability = self.base_fuel.copy()
        self.fire_state.fill(STATE_UNBURNED)
        self.fire_intensity.fill(0.0)

    def clone(self) -> "VirtualForest":
        """Create an independent deep copy of this virtual forest."""
        copy = VirtualForest(
            elevation=self.elevation,
            veg_type=self.veg_type,
            vegetation_density=self.vegetation_density,
            moisture=self.base_moisture,
            asset=self.asset,
            dist_road_m=self.dist_road_m,
            ignitions_hist=self.ignitions_hist,
        )
        copy.moisture = self.moisture.copy()
        copy.fuel_availability = self.fuel_availability.copy()
        copy.temperature = self.temperature.copy()
        copy.wind_exposure = self.wind_exposure.copy()
        copy.fire_state = self.fire_state.copy()
        copy.fire_intensity = self.fire_intensity.copy()
        copy.ambient_temp_c = self.ambient_temp_c
        copy.ambient_humidity_pct = self.ambient_humidity_pct
        copy.wind_speed_ms = self.wind_speed_ms
        copy.wind_to_deg = self.wind_to_deg
        return copy

    def get_cell(self, y: int, x: int) -> CellSnapshot:
        """Return a structured snapshot of cell (y, x)."""
        if not (0 <= y < GRID_SIZE and 0 <= x < GRID_SIZE):
            raise IndexError(f"Cell ({y}, {x}) out of bounds for {GRID_SIZE}x{GRID_SIZE} grid")
        vt = int(self.veg_type[y, x])
        fs = int(self.fire_state[y, x])
        fl = round(float(self.fuel_availability[y, x]), 3)
        return CellSnapshot(
            cell_id=y * GRID_SIZE + x,
            cell_code=f"R{y:02d}C{x:02d}",
            y=y,
            x=x,
            elevation=round(float(self.elevation[y, x]), 2),
            slope=round(float(self.slope[y, x]), 2),
            aspect_deg=round(float(self.aspect_deg[y, x]), 1),
            tpi=round(float(self.tpi[y, x]), 2),
            veg_type=vt,
            veg_name=VEG_NAMES[vt],
            vegetation_density=round(float(self.vegetation_density[y, x]), 3),
            fuel_availability=fl,
            fuel_load=fl,
            moisture=round(float(self.moisture[y, x]), 2),
            temperature=round(float(self.temperature[y, x]), 2),
            wind_exposure=round(float(self.wind_exposure[y, x]), 3),
            fire_state=fs,
            fire_state_name=STATE_NAMES[fs],
            fire_intensity=round(float(self.fire_intensity[y, x]), 3),
            dist_road_m=round(float(self.dist_road_m[y, x]), 1),
            is_asset=bool(self.asset[y, x]),
            data_source="synthetic-demo",
        )

    def export_env_grid_records(self) -> list[dict[str, Any]]:
        """Export all 4,096 cells with explicit Stage 1 environmental grid fields."""
        records: list[dict[str, Any]] = []
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                vt = int(self.veg_type[y, x])
                fs = int(self.fire_state[y, x])
                records.append({
                    "cell_id": y * GRID_SIZE + x,
                    "cell_code": f"R{y:02d}C{x:02d}",
                    "row": y,
                    "column": x,
                    "elevation": round(float(self.elevation[y, x]), 2),
                    "slope": round(float(self.slope[y, x]), 2),
                    "vegetation_density": round(float(self.vegetation_density[y, x]), 3),
                    "vegetation_type": vt,
                    "moisture": round(float(self.moisture[y, x]), 2),
                    "fuel_load": round(float(self.fuel_availability[y, x]), 3),
                    "wind_exposure": round(float(self.wind_exposure[y, x]), 3),
                    "fire_state": fs,
                })
        return records

    def has_invalid_values(self) -> dict[str, int]:
        """Verify there are no NaNs or Infs in any core grid layer."""
        layers = {
            "elevation": self.elevation,
            "slope": self.slope,
            "vegetation_density": self.vegetation_density,
            "fuel_availability": self.fuel_availability,
            "moisture": self.moisture,
            "temperature": self.temperature,
            "wind_exposure": self.wind_exposure,
            "fire_state": self.fire_state,
            "fire_intensity": self.fire_intensity,
        }
        return {k: int((~np.isfinite(v)).sum()) for k, v in layers.items()}

    def summary(self) -> dict[str, Any]:
        """Compute summary statistics for the entire virtual forest."""
        veg_counts = {
            VEG_NAMES[k]: int((self.veg_type == k).sum())
            for k in sorted(VEG_NAMES)
        }
        state_counts = {
            STATE_NAMES[k]: int((self.fire_state == k).sum())
            for k in (STATE_UNBURNED, STATE_BURNING, STATE_BURNED, STATE_FIREBREAK)
        }
        def stats(a: np.ndarray) -> dict[str, float]:
            return {
                "min": round(float(a.min()), 2),
                "mean": round(float(a.mean()), 2),
                "max": round(float(a.max()), 2),
            }

        return {
            "grid_shape": [GRID_SIZE, GRID_SIZE],
            "total_cells": TOTAL_CELLS,
            "cell_resolution_m": CELL_SIZE_M,
            "area_km": [AREA_KM, AREA_KM],
            "area_km2": round(TOTAL_CELLS * CELL_AREA_KM2, 2),
            "depot": list(BASE_DEPOT),
            "flammable_cells": int(self.flammable.sum()),
            "asset_cells": int(self.asset.sum()),
            "vegetation_breakdown": veg_counts,
            "fire_state_counts": state_counts,
            "attributes": {
                "elevation_m": stats(self.elevation),
                "slope_deg": stats(self.slope),
                "vegetation_density": stats(self.vegetation_density),
                "fuel_availability": stats(self.fuel_availability),
                "moisture_pct": stats(self.moisture),
                "temperature_c": stats(self.temperature),
                "wind_exposure": stats(self.wind_exposure),
                "fire_intensity": stats(self.fire_intensity),
                "dist_road_m": stats(self.dist_road_m),
            },
            "ambient_weather": {
                "temp_c": round(self.ambient_temp_c, 2),
                "humidity_pct": round(self.ambient_humidity_pct, 2),
                "wind_speed_ms": round(self.wind_speed_ms, 2),
                "wind_to_deg": round(self.wind_to_deg, 1),
            },
            "invalid_values": self.has_invalid_values(),
        }

    def to_grid_dict(self) -> dict[str, Any]:
        """Serialize static + dynamic arrays as compact JSON-ready lists for API/UI."""
        return {
            "grid_size": GRID_SIZE,
            "cell_size_m": CELL_SIZE_M,
            "depot": list(BASE_DEPOT),
            "elevation": np.round(self.elevation, 1).ravel().tolist(),
            "slope": np.round(self.slope, 1).ravel().tolist(),
            "veg_type": self.veg_type.ravel().tolist(),
            "vegetation_density": np.round(self.vegetation_density, 3).ravel().tolist(),
            "fuel_availability": np.round(self.fuel_availability, 3).ravel().tolist(),
            "moisture": np.round(self.moisture, 1).ravel().tolist(),
            "temperature": np.round(self.temperature, 1).ravel().tolist(),
            "wind_exposure": np.round(self.wind_exposure, 2).ravel().tolist(),
            "fire_state": self.fire_state.ravel().tolist(),
            "fire_intensity": np.round(self.fire_intensity, 2).ravel().tolist(),
            "asset": self.asset.ravel().tolist(),
            "dist_road_m": np.round(self.dist_road_m, 0).ravel().tolist(),
        }

    def render_preview_png(self, output_path: Path | str) -> Path:
        """Render a crisp 2x2 diagnostic preview of the 64x64 virtual forest."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        cell_px = 5
        panel_px = GRID_SIZE * cell_px  # 320x320
        pad = 22
        header_h = 34
        title_h = 46

        W = pad * 3 + panel_px * 2
        H = title_h + pad * 3 + (panel_px + header_h) * 2
        canvas = Image.new("RGB", (W, H), (21, 24, 27))
        draw = ImageDraw.Draw(canvas)

        draw.text(
            (pad, 14),
            f"FIRELINE AI - Stage 1: Virtual Forest (64x64 | 6.4 km x 6.4 km | 100 m cells | Wind {self.wind_speed_ms:.1f} m/s -> {self.wind_to_deg:.0f} deg)",
            fill=(233, 228, 218),
        )

        # Hillshade factor for vegetation panel
        e_pad = np.pad(self.elevation, 1, mode="edge")
        shade = np.clip(1.0 + (e_pad[2:, 2:] - e_pad[:-2, :-2]) * 0.006, 0.65, 1.35)

        veg_palette = np.array([
            [52, 73, 88],     # 0 non-flammable / water / rock
            [140, 160, 82],   # 1 grassland
            [92, 134, 68],    # 2 shrubland
            [48, 102, 58],    # 3 mixed forest
            [28, 74, 46],     # 4 dense forest
            [228, 218, 188],  # 5 settlement / asset
        ], dtype=np.float32)

        def color_ramp(arr: np.ndarray, c_low: tuple[int, int, int], c_high: tuple[int, int, int]) -> np.ndarray:
            lo, hi = float(arr.min()), float(arr.max())
            t = np.zeros_like(arr, dtype=np.float32) if hi <= lo else (arr - lo) / (hi - lo)
            t = np.clip(t, 0.0, 1.0)[..., None]
            return (np.array(c_low) * (1 - t) + np.array(c_high) * t).astype(np.uint8)

        # Panel 1: Vegetation + hillshade + road + depot
        p1 = np.clip(veg_palette[self.veg_type] * shade[..., None], 0, 255).astype(np.uint8)
        road_mask = self.dist_road_m <= 60.0
        p1[road_mask] = np.array([138, 128, 112], dtype=np.uint8)
        by, bx = BASE_DEPOT
        p1[max(0, by-1):by+2, max(0, bx-1):bx+2] = np.array([255, 176, 46], dtype=np.uint8)

        # Panel 2: Elevation & hillshade
        p2 = color_ramp(self.elevation, (36, 56, 48), (214, 198, 165))
        p2 = np.clip(p2.astype(np.float32) * (0.85 + 0.3 * (shade - 1.0))[..., None], 0, 255).astype(np.uint8)

        # Panel 3: Fuel availability (0..1)
        p3 = color_ramp(self.fuel_availability, (26, 36, 34), (212, 168, 52))

        # Panel 4: Wind exposure
        p4 = color_ramp(self.wind_exposure, (34, 62, 108), (226, 102, 48))

        panels = [
            (0, 0, f"Vegetation, Hillshade, Road & Depot ({int(self.asset.sum())} asset cells)", p1),
            (1, 0, f"Elevation ({self.elevation.min():.0f}-{self.elevation.max():.0f} m) & Slope (max {self.slope.max():.1f} deg)", p2),
            (0, 1, f"Fuel Availability (mean {self.fuel_availability.mean():.2f}, moisture {self.moisture.mean():.1f}%)", p3),
            (1, 1, f"Wind Exposure ({self.wind_exposure.min():.2f}-{self.wind_exposure.max():.2f}x)", p4),
        ]

        for col, row, title, rgb in panels:
            x0 = pad + col * (panel_px + pad)
            y0 = title_h + pad + row * (panel_px + header_h + pad)
            draw.text((x0, y0 + 2), title, fill=(185, 192, 196))
            img = Image.fromarray(rgb, mode="RGB").resize((panel_px, panel_px), Image.Resampling.NEAREST)
            canvas.paste(img, (x0, y0 + 20))
            draw.rectangle([x0 - 1, y0 + 19, x0 + panel_px, y0 + 20 + panel_px], outline=(58, 66, 72))

        canvas.save(out)
        return out
