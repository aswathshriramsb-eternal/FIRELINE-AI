"""MODEL 04 — Fire Impact Assessment AI.

Overlays current fire perimeters and predicted spread perimeters with traceable
geographical assets (OSM places, accommodations, water bodies, road corridors,
ESA WorldCover forest stands, and settlement clusters) on the 64x64 (100 m, EPSG:32643) grid.

Strictly separates:
- current_exposure
- forecast_exposure
- potential_damage_estimate (never presented as confirmed physical damage)
- data_uncertainty

Does not invent hospital/school or missing asset locations.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from pyproj import Transformer
from scipy.ndimage import distance_transform_edt

from backend.core.config import CELL_AREA_HA, CELL_SIZE_M, GRID_SIZE, OUTPUTS_DIR, ROOT_DIR, STATE_BURNED, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.spread_forecaster import SpreadForecaster
from backend.predictive.vulnerability import VulnerableRegionIdentifier

MODEL_04_EVAL_PATH = OUTPUTS_DIR / "models" / "model_04_evaluation.json"
MODEL_04_SAMPLE_PATH = OUTPUTS_DIR / "models" / "model_04_impact_sample.json"

_TO_UTM43N = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)


@dataclass(frozen=True)
class TraceableAsset:
    asset_id: str
    name: str
    category: str          # settlement | accommodation | water_resource | road_corridor | protected_forest | infrastructure
    importance: float      # [0..1]
    latitude: float
    longitude: float
    row: int
    col: int
    source: str
    source_uncertainty: float


def classify_impact_severity(score: float) -> str:
    if score >= 0.75:
        return "CRITICAL"
    if score >= 0.50:
        return "HIGH"
    if score >= 0.25:
        return "MODERATE"
    if score > 0.0:
        return "LOW"
    return "NONE"


@lru_cache(maxsize=1)
def _load_study_utm_bounds() -> dict[str, float]:
    meta_p = ROOT_DIR / "data" / "processed" / "nilgiris" / "nilgiris_meta.json"
    if meta_p.exists():
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        b = meta.get("study_area", {}).get("utm_bounds")
        if b:
            return {k: float(v) for k, v in b.items()}
    return {"west": 686900.0, "east": 693300.0, "south": 1255600.0, "north": 1262000.0}


def latlon_to_grid_rc(lat: float, lon: float, bounds: dict[str, float] | None = None) -> tuple[int, int] | None:
    """Project WGS84 (lat, lon) to EPSG:32643 and map to 64x64 grid (row, col), or None if outside bounds."""
    b = bounds or _load_study_utm_bounds()
    ux, uy = _TO_UTM43N.transform(float(lon), float(lat))
    if not (b["west"] <= ux <= b["east"] and b["south"] <= uy <= b["north"]):
        return None
    col = int(min(GRID_SIZE - 1, max(0, (ux - b["west"]) / CELL_SIZE_M)))
    row = int(min(GRID_SIZE - 1, max(0, (b["north"] - uy) / CELL_SIZE_M)))
    return row, col


@lru_cache(maxsize=1)
def _load_cached_osm_assets() -> list[TraceableAsset]:
    ov_p = ROOT_DIR / "data" / "processed" / "nilgiris_district" / "district_overview.json"
    if not ov_p.exists():
        return []
    ov = json.loads(ov_p.read_text(encoding="utf-8"))
    bounds = _load_study_utm_bounds()
    assets: list[TraceableAsset] = []

    for idx, p in enumerate(ov.get("places", [])):
        rc = latlon_to_grid_rc(p["lat"], p["lon"], bounds)
        if rc is None:
            continue
        assets.append(
            TraceableAsset(
                asset_id=f"OSM-PLACE-{idx}",
                name=str(p["name"]),
                category="settlement",
                importance=0.95,
                latitude=float(p["lat"]),
                longitude=float(p["lon"]),
                row=rc[0],
                col=rc[1],
                source="OpenStreetMap (cached places)",
                source_uncertainty=0.15,
            )
        )

    for idx, a in enumerate(ov.get("accommodations", [])):
        rc = latlon_to_grid_rc(a["lat"], a["lon"], bounds)
        if rc is None:
            continue
        assets.append(
            TraceableAsset(
                asset_id=f"OSM-ACCOM-{idx}",
                name=str(a.get("name", f"Accommodation {idx}")),
                category="accommodation",
                importance=0.82,
                latitude=float(a["lat"]),
                longitude=float(a["lon"]),
                row=rc[0],
                col=rc[1],
                source="OpenStreetMap (cached accommodations)",
                source_uncertainty=0.18,
            )
        )
    return assets


class FireImpactAssessor:
    """Computes current/forecast exposure, potential damage estimates, and priority assets."""

    def __init__(self) -> None:
        self.forecaster = SpreadForecaster()

    def assess(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        horizon_steps: int = 12,
        num_rollouts: int = 6,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        f = engine.forest
        st = f.fire_state
        current_fire = (st == STATE_BURNING) | (st == STATE_BURNED)

        fc = self.forecaster.forecast(engine, wx, horizon_steps=horizon_steps, num_rollouts=num_rollouts)
        spread_prob = np.asarray(fc["exposure_prob"], dtype=np.float32)
        fc_uncert = np.asarray(fc["uncertainty"], dtype=np.float32)
        forecast_mask = spread_prob >= 0.35

        # Distance transforms (m) to current and predicted perimeters
        dist_cur_m = (
            distance_transform_edt(~current_fire) * float(CELL_SIZE_M)
            if current_fire.any()
            else np.full((GRID_SIZE, GRID_SIZE), 9999.0, dtype=np.float32)
        )
        dist_fc_m = (
            distance_transform_edt(~forecast_mask) * float(CELL_SIZE_M)
            if forecast_mask.any()
            else np.full((GRID_SIZE, GRID_SIZE), 9999.0, dtype=np.float32)
        )

        current_exposure_map = np.where(
            current_fire, 1.0, np.exp(-dist_cur_m / 450.0) * (dist_cur_m <= 800.0)
        ).astype(np.float32)
        forecast_exposure_map = np.clip(
            np.maximum(spread_prob, np.exp(-dist_fc_m / 450.0) * (dist_fc_m <= 800.0) * 0.65),
            0.0,
            1.0,
        ).astype(np.float32)

        # Combine traceable OSM assets + grid-derived VulnerableRegionIdentifier regions
        vri = VulnerableRegionIdentifier(f)
        importance_map = vri.asset_mask.copy()
        osm_assets = _load_cached_osm_assets()
        for a in osm_assets:
            importance_map[a.row, a.col] = max(importance_map[a.row, a.col], a.importance)

        asset_exposure_map = np.clip(
            np.maximum(current_exposure_map, forecast_exposure_map) * (0.35 + 0.65 * importance_map),
            0.0,
            1.0,
        ).astype(np.float32)
        potential_damage_map = np.clip(
            importance_map * (0.65 * np.maximum(current_exposure_map, forecast_exposure_map) + 0.35 * np.maximum(f.fire_intensity, spread_prob)),
            0.0,
            1.0,
        ).astype(np.float32)

        sev_grid = [[classify_impact_severity(float(asset_exposure_map[r, c])) for c in range(GRID_SIZE)] for r in range(GRID_SIZE)]

        # Build priority asset list (real OSM assets inside study area + grid regions)
        priority_assets: list[dict[str, Any]] = []
        for a in osm_assets:
            cur_exp = float(current_exposure_map[a.row, a.col])
            fc_exp = float(forecast_exposure_map[a.row, a.col])
            pot_dmg = float(potential_damage_map[a.row, a.col])
            uncert = float(np.clip(a.source_uncertainty + 0.5 * fc_uncert[a.row, a.col], 0.0, 1.0))
            if max(cur_exp, fc_exp) > 0.05:
                priority_assets.append({
                    **asdict(a),
                    "distance_to_current_m": round(float(dist_cur_m[a.row, a.col]), 1),
                    "distance_to_forecast_m": round(float(dist_fc_m[a.row, a.col]), 1),
                    "current_exposure": round(cur_exp, 3),
                    "forecast_exposure": round(fc_exp, 3),
                    "potential_damage_estimate": round(pot_dmg, 3),
                    "data_uncertainty": round(uncert, 3),
                    "impact_severity": classify_impact_severity(max(cur_exp, fc_exp) * a.importance),
                })

        for reg in vri.regions:
            ry, rx = reg.centroid
            cur_exp = float(max(current_exposure_map[y, x] for y, x in reg.cells))
            fc_exp = float(max(forecast_exposure_map[y, x] for y, x in reg.cells))
            pot_dmg = float(max(potential_damage_map[y, x] for y, x in reg.cells))
            uncert = float(np.clip((0.30 if reg.is_demo_asset else 0.15) + 0.5 * fc_uncert[ry, rx], 0.0, 1.0))
            if max(cur_exp, fc_exp) > 0.05:
                priority_assets.append({
                    "asset_id": reg.region_id,
                    "name": reg.name,
                    "category": reg.asset_type,
                    "importance": reg.importance,
                    "row": ry,
                    "col": rx,
                    "source": "Grid / WorldCover derived region",
                    "distance_to_current_m": round(float(min(dist_cur_m[y, x] for y, x in reg.cells)), 1),
                    "distance_to_forecast_m": round(float(min(dist_fc_m[y, x] for y, x in reg.cells)), 1),
                    "current_exposure": round(cur_exp, 3),
                    "forecast_exposure": round(fc_exp, 3),
                    "potential_damage_estimate": round(pot_dmg, 3),
                    "data_uncertainty": round(uncert, 3),
                    "impact_severity": classify_impact_severity(max(cur_exp, fc_exp) * reg.importance),
                })

        priority_assets.sort(key=lambda d: (d["potential_damage_estimate"], d["forecast_exposure"]), reverse=True)

        # Environmental exposure breakdown by vegetation / land-cover class
        veg_names = {1: "grassland", 2: "shrubland", 3: "mixed_forest", 4: "dense_forest", 5: "built_up_settlement"}
        env_exposure: dict[str, Any] = {}
        for vt_code, vt_label in veg_names.items():
            mask_vt = f.veg_type == vt_code
            env_exposure[vt_label] = {
                "total_ha": round(int(mask_vt.sum()) * CELL_AREA_HA, 1),
                "current_affected_ha": round(int((mask_vt & current_fire).sum()) * CELL_AREA_HA, 1),
                "forecast_exposed_ha": round(int((mask_vt & forecast_mask).sum()) * CELL_AREA_HA, 1),
            }

        out = {
            "model_id": "MODEL_04_FIRE_IMPACT_ASSESSMENT",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "crs_metric": "EPSG:32643",
            "grid_shape": [GRID_SIZE, GRID_SIZE],
            "disclaimer": "EXPOSURE & POTENTIAL DAMAGE ESTIMATES ONLY — not confirmed physical damage.",
            "asset_coverage": {
                "osm_places_in_study_area": sum(1 for a in osm_assets if a.category == "settlement"),
                "osm_accommodations_in_study_area": sum(1 for a in osm_assets if a.category == "accommodation"),
                "grid_regions_discovered": len(vri.regions),
                "hospitals_and_schools": "unavailable_in_cached_osm_extract (not invented)",
            },
            "summary": {
                "current_affected_ha": round(int(current_fire.sum()) * CELL_AREA_HA, 2),
                "forecast_exposed_ha": round(int(forecast_mask.sum()) * CELL_AREA_HA, 2),
                "exposed_priority_assets_count": len(priority_assets),
                "exposed_road_cells": int(((f.dist_road_m <= 60.0) & (current_fire | forecast_mask)).sum()),
                "exposed_settlement_cells": int(((f.asset > 0) & (current_fire | forecast_mask)).sum()),
            },
            "environmental_exposure_report": env_exposure,
            "priority_asset_list": priority_assets[:25],
            "maps": {
                "current_exposure_map": np.round(current_exposure_map, 3).tolist(),
                "forecast_exposure_map": np.round(forecast_exposure_map, 3).tolist(),
                "asset_exposure_map": np.round(asset_exposure_map, 3).tolist(),
                "potential_damage_map": np.round(potential_damage_map, 3).tolist(),
                "impact_severity_map": sev_grid,
            },
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out
