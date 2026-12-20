"""Bridge between FIRELINE AI simulation/predictive state (port 8005) and FIRELINE ALERT Dual Notification Hub (port 8010)."""
from __future__ import annotations

import math
import os
from typing import Any
from uuid import uuid4

import httpx
import numpy as np

from backend.core.config import CELL_AREA_HA, GRID_SIZE, STATE_BURNED, STATE_BURNING


def resolve_alert_hub_url(override_url: str | None = None) -> str:
    return (override_url or os.environ.get("FIRELINE_ALERT_URL") or "http://127.0.0.1:8010").strip().rstrip("/")


def _server_auth_headers() -> dict[str, str]:
    headers: dict[str, str] = {"Content-Type": "application/json"}
    api_key = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    ops_tok = os.environ.get("FIRELINE_OPERATIONS_TOKEN", "").strip()
    if api_key:
        headers["X-API-Key"] = api_key
    if ops_tok:
        headers["X-Ops-Token"] = ops_tok
    return headers


def extract_simulation_impact_summary(
    session: Any,
    geo_extra: dict[str, Any],
    active_dataset: str,
    impact_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Derive incident coordinates, impact radius, bbox, and exposed settlements from live simulation state."""
    forest = session.engine.forest
    burning = forest.fire_state == STATE_BURNING
    burn_indices = np.argwhere(burning)

    center_lat = float(geo_extra.get("center_lat", 11.3820)) if geo_extra else 11.3820
    center_lon = float(geo_extra.get("center_lon", 76.7420)) if geo_extra else 76.7420

    lats_flat = geo_extra.get("lat") if geo_extra else None
    lons_flat = geo_extra.get("lon") if geo_extra else None

    impact_bbox: dict[str, float] | None = None
    if len(burn_indices) > 0 and lats_flat and lons_flat and len(lats_flat) == GRID_SIZE * GRID_SIZE:
        fire_lats = [float(lats_flat[int(r) * GRID_SIZE + int(c)]) for r, c in burn_indices]
        fire_lons = [float(lons_flat[int(r) * GRID_SIZE + int(c)]) for r, c in burn_indices]
        center_lat = float(np.mean(fire_lats))
        center_lon = float(np.mean(fire_lons))
        pad_deg = 0.009  # ~1 km forecast buffer around active perimeter
        impact_bbox = {
            "min_lat": round(min(fire_lats) - pad_deg, 6),
            "max_lat": round(max(fire_lats) + pad_deg, 6),
            "min_lon": round(min(fire_lons) - pad_deg, 6),
            "max_lon": round(max(fire_lons) + pad_deg, 6),
        }
        lat_span_km = max(1.0, (max(fire_lats) - min(fire_lats)) * 111.32 + 1.5)
        lon_span_km = max(1.0, (max(fire_lons) - min(fire_lons)) * 111.32 * math.cos(math.radians(center_lat)) + 1.5)
        impact_radius_km = round(min(12.0, max(1.5, 0.5 * math.hypot(lat_span_km, lon_span_km))), 2)
    else:
        impact_radius_km = 2.0
        impact_bbox = {
            "min_lat": round(center_lat - 0.018, 6),
            "max_lat": round(center_lat + 0.018, 6),
            "min_lon": round(center_lon - 0.018, 6),
            "max_lon": round(center_lon + 0.018, 6),
        }

    burning_cells = int(burning.sum())
    burned_ha = round(float(((forest.fire_state == STATE_BURNED) | burning).sum() * CELL_AREA_HA), 2)
    settlements: list[str] = []
    if impact_report:
        for asset in impact_report.get("priority_assets", [])[:12]:
            if asset.get("category") in ("settlement", "accommodation") and asset.get("name"):
                settlements.append(str(asset["name"]))

    severity = "MODERATE"
    if burning_cells >= 25 or burned_ha >= 25.0:
        severity = "CRITICAL"
    elif burning_cells >= 5 or burned_ha >= 5.0:
        severity = "HIGH"

    return {
        "dataset": active_dataset,
        "step": int(session.engine.step_count),
        "sim_minutes": int(session.engine.step_count * 10),
        "burning_cells": burning_cells,
        "burned_ha": burned_ha,
        "severity": severity,
        "latitude": round(center_lat, 6),
        "longitude": round(center_lon, 6),
        "impact_radius_km": impact_radius_km,
        "impact_bbox": impact_bbox,
        "affected_settlements": settlements,
        "affected_zone": f"Nilgiris ({active_dataset}) 6.4 km Twin Grid · T+{session.engine.step_count * 10}m",
    }


def dispatch_simulation_to_alert_hub(
    summary: dict[str, Any],
    event_type: str = "FIRE_IGNITION",
    location_name: str | None = None,
    custom_message: str | None = None,
    dispatch_operations: bool = True,
    create_community_proposal: bool = True,
    is_ml_prediction_only: bool = False,
    target_url: str | None = None,
) -> dict[str, Any]:
    """Send live simulation incident to System A (Operations) and optional System B Proposal (never auto-approved)."""
    inc_id = f"INC-SIM-S{summary['step']}-{uuid4().hex[:6].upper()}"
    loc = (location_name or f"Ooty–Coonoor Sector (Step {summary['step']})").strip()
    msg = custom_message or (
        f"[DEMO / SIMULATION] Simulation step {summary['step']} ({summary['sim_minutes']} min): "
        f"{summary['burning_cells']} burning cells, {summary['burned_ha']} ha affected."
    )

    incident_payload = {
        "incident_id": inc_id,
        "event_type": event_type,
        "source": "FIRELINE_AI_SIM",
        "simulation_mode": True,
        "is_verified_observation": False,
        "is_ml_prediction_only": is_ml_prediction_only,
        "severity": summary["severity"],
        "location_name": loc,
        "latitude": summary["latitude"],
        "longitude": summary["longitude"],
        "impact_radius_km": summary["impact_radius_km"],
        "impact_bbox": summary["impact_bbox"],
        "affected_zone": summary["affected_zone"],
        "affected_settlements": summary["affected_settlements"],
        "summary": msg,
        "metadata": {
            "step": summary["step"],
            "burning_cells": summary["burning_cells"],
            "burned_ha": summary["burned_ha"],
            "dataset": summary["dataset"],
        },
    }

    hub_url = resolve_alert_hub_url(target_url)
    headers = _server_auth_headers()
    result: dict[str, Any] = {
        "hub_url": hub_url,
        "incident_id": inc_id,
        "summary": summary,
        "incident_created": False,
        "operations_alert": None,
        "community_proposal": None,
        "errors": [],
    }

    try:
        with httpx.Client(timeout=8.0) as client:
            inc_resp = client.post(f"{hub_url}/api/incidents", json=incident_payload, headers=headers)
            inc_resp.raise_for_status()
            result["incident_created"] = True
            result["incident"] = inc_resp.json().get("incident")

            if dispatch_operations:
                ops_payload = {
                    "incident_id": inc_id,
                    "event_type": event_type,
                    "severity": summary["severity"],
                    "location_name": loc,
                    "latitude": summary["latitude"],
                    "longitude": summary["longitude"],
                    "affected_zone": summary["affected_zone"],
                    "source": "FIRELINE_AI_SIM",
                    "simulation_mode": True,
                    "message_en": msg,
                }
                ops_resp = client.post(f"{hub_url}/api/operations/alerts", json=ops_payload, headers=headers)
                ops_resp.raise_for_status()
                result["operations_alert"] = ops_resp.json().get("alert")

            if create_community_proposal:
                prop_payload = {
                    "incident_id": inc_id,
                    "severity": summary["severity"],
                    "message_en": (
                        f"[DEMO / SIMULATION] Wildfire impact zone near {loc} "
                        f"(radius {summary['impact_radius_km']} km). Awaiting duty officer authorisation."
                    ),
                    "proposed_by": "fireline-simulation-engine",
                    "simulation_mode": True,
                    "source": "FIRELINE_AI_SIM",
                }
                prop_resp = client.post(f"{hub_url}/api/community/proposals", json=prop_payload, headers=headers)
                prop_resp.raise_for_status()
                result["community_proposal"] = prop_resp.json()
    except Exception as exc:
        result["errors"].append(str(exc))
    return result
