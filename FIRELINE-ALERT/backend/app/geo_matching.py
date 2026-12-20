"""Geographical matching & Nilgiris OSM settlement lookup for System B Community Alerts."""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.models import (
    CommunitySubscriptionRecord,
    ImpactBBox,
    IncidentRecord,
    MatchedSubscriptionInfo,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
DISTRICT_OVERVIEW_PATH = REPO_ROOT / "data" / "processed" / "nilgiris_district" / "district_overview.json"

# Fallback reference towns strictly from the Nilgiris study area if district_overview.json is unavailable in isolated unit tests
DEFAULT_NILGIRIS_LOCALITIES: list[dict[str, Any]] = [
    {"name": "Udhagamandalam", "kind": "town", "lat": 11.41268, "lon": 76.70305},
    {"name": "Coonoor", "kind": "town", "lat": 11.34594, "lon": 76.79653},
    {"name": "Lovedale", "kind": "village", "lat": 11.37670, "lon": 76.70204},
    {"name": "Ketti Valley", "kind": "village", "lat": 11.37991, "lon": 76.73123},
    {"name": "Yellanalli", "kind": "village", "lat": 11.37821, "lon": 76.74400},
    {"name": "Periya Bikkatty", "kind": "village", "lat": 11.37432, "lon": 76.75130},
    {"name": "Pykara", "kind": "village", "lat": 11.46641, "lon": 76.60351},
    {"name": "Kattabettu", "kind": "village", "lat": 11.41213, "lon": 76.81103},
    {"name": "Aravenu", "kind": "village", "lat": 11.40886, "lon": 76.87402},
    {"name": "Burliar", "kind": "village", "lat": 11.34404, "lon": 76.84880},
    {"name": "Ithalar", "kind": "village", "lat": 11.34281, "lon": 76.63802},
    {"name": "Kotagiri", "kind": "town", "lat": 11.42160, "lon": 76.86170},
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


@lru_cache(maxsize=1)
def load_nilgiris_localities() -> list[dict[str, Any]]:
    """Load real OSM places from Nilgiris district overview without fabricating settlements."""
    if DISTRICT_OVERVIEW_PATH.exists():
        try:
            data = json.loads(DISTRICT_OVERVIEW_PATH.read_text(encoding="utf-8"))
            places = data.get("places", [])
            cleaned: list[dict[str, Any]] = []
            seen: set[str] = set()
            for p in places:
                name = str(p.get("name", "")).strip()
                if not name or name.lower() in seen:
                    continue
                if p.get("lat") is None or p.get("lon") is None:
                    continue
                seen.add(name.lower())
                cleaned.append(
                    {
                        "name": name,
                        "kind": str(p.get("kind", "place")),
                        "lat": round(float(p["lat"]), 6),
                        "lon": round(float(p["lon"]), 6),
                        "source": "OpenStreetMap (cached Nilgiris dataset)",
                    }
                )
            if cleaned:
                return cleaned
        except Exception:
            pass
    return [
        {**item, "source": "Nilgiris Reference Gazetteer"}
        for item in DEFAULT_NILGIRIS_LOCALITIES
    ]


def _circle_intersects_bbox(lat: float, lon: float, radius_km: float, bbox: ImpactBBox) -> bool:
    clamped_lat = min(max(lat, bbox.min_lat), bbox.max_lat)
    clamped_lon = min(max(lon, bbox.min_lon), bbox.max_lon)
    return haversine_km(lat, lon, clamped_lat, clamped_lon) <= radius_km


def match_community_subscriptions(
    incident: IncidentRecord,
    subscriptions: list[CommunitySubscriptionRecord],
) -> list[MatchedSubscriptionInfo]:
    """Determine which voluntary community subscriptions intersect the incident's impact zone, with explanation."""
    matched: list[MatchedSubscriptionInfo] = []
    for sub in subscriptions:
        if not sub.active:
            continue
        dist_km = round(haversine_km(incident.latitude, incident.longitude, sub.latitude, sub.longitude), 3)
        radial_limit = round(incident.impact_radius_km + sub.radius_km, 3)
        radial_hit = dist_km <= radial_limit
        bbox_hit = (
            _circle_intersects_bbox(sub.latitude, sub.longitude, sub.radius_km, incident.impact_bbox)
            if incident.impact_bbox is not None
            else False
        )
        settlement_hit = any(
            s.strip().lower() == sub.locality_name.strip().lower()
            for s in incident.affected_settlements
        )
        if radial_hit or bbox_hit or settlement_hit:
            reasons: list[str] = []
            if radial_hit:
                reasons.append(
                    f"Distance {dist_km:.2f} km <= combined impact ({incident.impact_radius_km:.2f} km) + subscription ({sub.radius_km:.2f} km) radius"
                )
            if bbox_hit:
                reasons.append("Subscribed zone intersects predicted impact bounding box")
            if settlement_hit:
                reasons.append(f"Locality '{sub.locality_name}' is inside affected_settlements")
            matched.append(
                MatchedSubscriptionInfo(
                    subscription_id=sub.subscription_id,
                    subscriber_label=sub.subscriber_label,
                    locality_name=sub.locality_name,
                    distance_km=dist_km,
                    incident_radius_km=incident.impact_radius_km,
                    subscription_radius_km=sub.radius_km,
                    bbox_intersect=bbox_hit,
                    reason="; ".join(reasons),
                    language_pref=sub.language_pref,
                    delivery_channel=sub.delivery_channel,
                    device_id=sub.device_id,
                )
            )
    matched.sort(key=lambda m: m.distance_km)
    return matched


def find_settlements_within_impact(
    latitude: float,
    longitude: float,
    impact_radius_km: float,
    impact_bbox: ImpactBBox | None = None,
    limit: int = 20,
) -> list[str]:
    """Return traceable OSM localities intersecting the incident impact area."""
    hits: list[tuple[float, str]] = []
    for place in load_nilgiris_localities():
        d = haversine_km(latitude, longitude, float(place["lat"]), float(place["lon"]))
        in_bbox = (
            impact_bbox is not None
            and impact_bbox.min_lat <= float(place["lat"]) <= impact_bbox.max_lat
            and impact_bbox.min_lon <= float(place["lon"]) <= impact_bbox.max_lon
        )
        if d <= impact_radius_km or in_bbox:
            hits.append((d, str(place["name"])))
    hits.sort(key=lambda x: x[0])
    return [name for _, name in hits[:limit]]
