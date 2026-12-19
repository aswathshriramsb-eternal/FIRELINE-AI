"""MODEL 09 — Evacuation Risk & Route Assessment AI.

Assesses potential wildfire and smoke exposure along mapped OpenStreetMap road networks
inside the 64x64 (100 m, EPSG:32643) Nilgiris study area, and compares shortest vs.
exposure-penalised Dijkstra routes.

Strict safety & honesty rules:
- Never designates any route as "SAFE" or guarantees passability.
- Clearly marks outputs as simulation/planning demonstrations, NOT authoritative public
  evacuation instructions.
"""
from __future__ import annotations

import heapq
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from scipy.ndimage import distance_transform_edt

from backend.core.config import BASE_DEPOT, CELL_SIZE_M, GRID_SIZE, OUTPUTS_DIR, ROOT_DIR, STATE_BURNED, STATE_BURNING
from backend.core.environment import WeatherPoint
from backend.core.fire_engine import FireSimulationEngine
from backend.core.forest import VirtualForest
from backend.predictive.model_04_impact import _load_cached_osm_assets, latlon_to_grid_rc
from backend.predictive.model_07_smoke import SmokeDispersionPredictor
from backend.predictive.spread_forecaster import SpreadForecaster

MODEL_09_EVAL_PATH = OUTPUTS_DIR / "models" / "model_09_evaluation.json"
MODEL_09_SAMPLE_PATH = OUTPUTS_DIR / "models" / "model_09_routes_sample.json"


@dataclass(frozen=True)
class RoadSegment:
    osm_id: int
    name: str
    highway_class: str
    cells: tuple[tuple[int, int], ...]
    length_km: float


def classify_route_exposure(score: float) -> str:
    """Risk categories that never designate a route as 'SAFE' or guarantee passability."""
    if score >= 0.55:
        return "HIGH_EXPOSURE_AVOID"
    if score >= 0.25:
        return "MODERATE_EXPOSURE"
    return "LOW_OBSERVED_EXPOSURE"


@lru_cache(maxsize=1)
def load_study_road_segments() -> list[RoadSegment]:
    """Load real OSM road polylines from nilgiris_roads_raw.json inside the 64x64 study bounds."""
    path = ROOT_DIR / "data" / "raw" / "nilgiris_district" / "nilgiris_roads_raw.json"
    if not path.exists():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    segments: list[RoadSegment] = []
    for el in raw.get("elements", []):
        geom = el.get("geometry", [])
        if len(geom) < 2:
            continue
        tags = el.get("tags", {})
        cells: list[tuple[int, int]] = []
        length_m = 0.0
        prev_rc: tuple[int, int] | None = None
        for pt in geom:
            rc = latlon_to_grid_rc(float(pt["lat"]), float(pt["lon"]))
            if rc is None:
                continue
            if prev_rc is not None and prev_rc != rc:
                # Rasterize step between consecutive road vertices
                steps = max(abs(rc[0] - prev_rc[0]), abs(rc[1] - prev_rc[1]))
                for k in range(1, steps + 1):
                    ry = int(round(prev_rc[0] + (rc[0] - prev_rc[0]) * (k / steps)))
                    rx = int(round(prev_rc[1] + (rc[1] - prev_rc[1]) * (k / steps)))
                    if not cells or cells[-1] != (ry, rx):
                        cells.append((ry, rx))
                length_m += math.hypot(rc[0] - prev_rc[0], rc[1] - prev_rc[1]) * float(CELL_SIZE_M)
            elif not cells:
                cells.append(rc)
            prev_rc = rc

        if len(cells) >= 2:
            segments.append(
                RoadSegment(
                    osm_id=int(el["id"]),
                    name=str(tags.get("name") or tags.get("ref") or f"OSM Road #{el['id']}"),
                    highway_class=str(tags.get("highway", "road")),
                    cells=tuple(cells),
                    length_km=round(max(0.1, length_m / 1000.0), 2),
                )
            )
    return segments


def _build_road_graph(segments: list[RoadSegment], forest: VirtualForest) -> tuple[dict[tuple[int, int], list[tuple[int, int]]], bool]:
    adj: dict[tuple[int, int], set[tuple[int, int]]] = {}
    for seg in segments:
        for a, b in zip(seg.cells[:-1], seg.cells[1:]):
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
    used_osm = len(adj) > 0
    if not used_osm:
        # Fallback to forest.dist_road_m <= 60 corridor if OSM file is absent
        pts = np.argwhere(forest.dist_road_m <= 60.0)
        pt_set = {(int(r), int(c)) for r, c in pts}
        for r, c in pt_set:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if (dy != 0 or dx != 0) and (r + dy, c + dx) in pt_set:
                        adj.setdefault((r, c), set()).add((r + dy, c + dx))
    return {k: sorted(v) for k, v in adj.items()}, used_osm


def _dijkstra_route(
    adj: dict[tuple[int, int], list[tuple[int, int]]],
    start: tuple[int, int],
    goal: tuple[int, int],
    exposure_grid: np.ndarray,
    exposure_weight: float,
) -> list[tuple[int, int]]:
    if start not in adj or goal not in adj:
        return []
    pq: list[tuple[float, tuple[int, int]]] = [(0.0, start)]
    dist: dict[tuple[int, int], float] = {start: 0.0}
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}

    while pq:
        cost, u = heapq.heappop(pq)
        if u == goal:
            break
        if cost > dist.get(u, float("inf")):
            continue
        for v in adj.get(u, []):
            step_km = math.hypot(v[0] - u[0], v[1] - u[1]) * 0.1
            edge_cost = step_km * (1.0 + exposure_weight * float(exposure_grid[v[0], v[1]]))
            nc = cost + edge_cost
            if nc < dist.get(v, float("inf")):
                dist[v] = nc
                parent[v] = u
                heapq.heappush(pq, (nc, v))

    if goal not in parent:
        return []
    path: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = goal
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path


class EvacuationRouteAssessor:
    """Evaluates road-segment wildfire/smoke exposure and compares alternative routes."""

    def __init__(self) -> None:
        self.forecaster = SpreadForecaster()
        self.smoke_pred = SmokeDispersionPredictor()

    def assess(
        self,
        engine: FireSimulationEngine,
        wx: WeatherPoint,
        horizon_steps: int = 12,
        save_path: Path | str | None = None,
    ) -> dict[str, Any]:
        f = engine.forest
        st = f.fire_state
        current_fire = (st == STATE_BURNING) | (st == STATE_BURNED)
        fc = self.forecaster.forecast(engine, wx, horizon_steps=horizon_steps, num_rollouts=4)
        spread_prob = np.asarray(fc["exposure_prob"], dtype=np.float32)
        arr_steps = np.asarray(fc["arrival_step"], dtype=np.float32)
        smoke = self.smoke_pred.predict(f, wx, horizon_min=horizon_steps * 10)
        smoke_grid = np.asarray(smoke["relative_concentration_grid"], dtype=np.float32)

        pred_fire = current_fire | (spread_prob >= 0.35)
        dist_pred_m = (
            distance_transform_edt(~pred_fire) * float(CELL_SIZE_M)
            if pred_fire.any()
            else np.full((GRID_SIZE, GRID_SIZE), 9999.0, dtype=np.float32)
        )
        prox_risk = np.where(pred_fire, 1.0, np.exp(-dist_pred_m / 350.0) * (dist_pred_m <= 700.0)).astype(np.float32)
        combined_exposure = np.clip(0.60 * np.maximum(spread_prob, prox_risk) + 0.40 * smoke_grid, 0.0, 1.0).astype(np.float32)

        segments = load_study_road_segments()
        adj, used_osm = _build_road_graph(segments, f)

        # Build 64x64 route exposure map & score affected segments
        route_exposure_map = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.float32)
        for rc in adj:
            route_exposure_map[rc[0], rc[1]] = combined_exposure[rc[0], rc[1]]

        affected_segments: list[dict[str, Any]] = []
        for seg in segments:
            exps = [float(combined_exposure[r, c]) for r, c in seg.cells]
            max_exp = max(exps)
            min_dist = min(float(dist_pred_m[r, c]) for r, c in seg.cells)
            min_arr = min(float(arr_steps[r, c]) * 10.0 for r, c in seg.cells)
            max_smk = max(float(smoke_grid[r, c]) for r, c in seg.cells)
            if max_exp >= 0.10 or min_dist <= 600.0:
                affected_segments.append({
                    "osm_id": seg.osm_id,
                    "name": seg.name,
                    "highway_class": seg.highway_class,
                    "length_km": seg.length_km,
                    "max_exposure": round(max_exp, 3),
                    "min_distance_to_predicted_fire_m": round(min_dist, 1),
                    "min_arrival_time_min": round(min_arr, 1),
                    "max_smoke_concentration": round(max_smk, 3),
                    "exposure_category": classify_route_exposure(max_exp),
                })
        affected_segments.sort(key=lambda d: (d["max_exposure"], -d["min_distance_to_predicted_fire_m"]), reverse=True)

        # Route comparison from an exposed road node to a distant boundary/depot node
        route_comparison: dict[str, Any] = {"available": False}
        nodes = sorted(adj.keys())
        if len(nodes) >= 2:
            # Pick road node closest to active fire (or study center) and farthest road node as egress candidate
            cy, cx = (int(np.where(current_fire)[0].mean()), int(np.where(current_fire)[1].mean())) if current_fire.any() else (32, 32)
            start_node = min(nodes, key=lambda rc: math.hypot(rc[0] - cy, rc[1] - cx))
            goal_node = max(nodes, key=lambda rc: math.hypot(rc[0] - cy, rc[1] - cx))
            p_short = _dijkstra_route(adj, start_node, goal_node, combined_exposure, exposure_weight=0.0)
            p_low = _dijkstra_route(adj, start_node, goal_node, combined_exposure, exposure_weight=8.0)

            def _summarize_path(path: list[tuple[int, int]]) -> dict[str, Any]:
                if not path:
                    return {"connected": False}
                len_km = sum(math.hypot(b[0] - a[0], b[1] - a[1]) * 0.1 for a, b in zip(path[:-1], path[1:]))
                max_e = max(float(combined_exposure[r, c]) for r, c in path)
                mean_e = float(np.mean([combined_exposure[r, c] for r, c in path]))
                min_d = min(float(dist_pred_m[r, c]) for r, c in path)
                return {
                    "connected": True,
                    "cells_count": len(path),
                    "route_length_km": round(len_km, 2),
                    "max_exposure": round(max_e, 3),
                    "mean_exposure": round(mean_e, 3),
                    "min_distance_to_predicted_fire_m": round(min_d, 1),
                    "exposure_category": classify_route_exposure(max_e),
                    "path_cells": [list(p) for p in path],
                }

            route_comparison = {
                "available": True,
                "start_cell": list(start_node),
                "egress_candidate_cell": list(goal_node),
                "shortest_route": _summarize_path(p_short),
                "lower_exposure_route": _summarize_path(p_low),
            }

        # Critical locations (OSM settlements + depot)
        critical_locs: list[dict[str, Any]] = []
        for a in _load_cached_osm_assets()[:20]:
            e_val = float(combined_exposure[a.row, a.col])
            if e_val >= 0.05:
                critical_locs.append({
                    "name": a.name,
                    "category": a.category,
                    "row": a.row,
                    "col": a.col,
                    "exposure": round(e_val, 3),
                    "exposure_category": classify_route_exposure(e_val),
                })

        out = {
            "model_id": "MODEL_09_EVACUATION_ROUTE_ASSESSMENT",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "disclaimer": "SIMULATION & PLANNING DEMONSTRATION ONLY — not authoritative public evacuation instructions. Routes are never guaranteed passable or safe.",
            "road_network_source": "OpenStreetMap (cached nilgiris_roads_raw.json)" if used_osm else "Grid road proximity fallback",
            "route_data_completeness": round(min(1.0, len(adj) / 250.0), 3) if used_osm else 0.35,
            "total_study_segments": len(segments),
            "affected_segments_count": len(affected_segments),
            "affected_road_segments": affected_segments[:20],
            "critical_location_exposure": critical_locs,
            "route_comparison": route_comparison,
            "uncertainty_indicator": round(float(np.mean(fc["uncertainty"])) * 0.5 + (0.20 if used_osm else 0.45), 3),
            "route_exposure_map": np.round(route_exposure_map, 3).tolist(),
        }
        if save_path is not None:
            p = Path(save_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, indent=2), encoding="utf-8")
        return out
