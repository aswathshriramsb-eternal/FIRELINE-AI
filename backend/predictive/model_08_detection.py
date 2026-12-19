"""MODEL 08 — Fire Detection & Incident Verification AI.

Processes satellite hotspot observations (NASA FIRMS MODIS/VIIRS CSV when imported),
historical records, and manually submitted demonstration incidents.

Verification states:
- UNVERIFIED
- POTENTIAL_DETECTION
- CORROBORATED_DETECTION
- CONFIRMED_BY_AUTHORISED_SOURCE
- RESOLVED

Strict rule: Satellite hotspots are NEVER automatically marked CONFIRMED_BY_AUTHORISED_SOURCE.
Demo-submitted incidents always retain `is_simulation = True`.
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from backend.core.config import OUTPUTS_DIR, ROOT_DIR

VerificationStatus = Literal[
    "UNVERIFIED",
    "POTENTIAL_DETECTION",
    "CORROBORATED_DETECTION",
    "CONFIRMED_BY_AUTHORISED_SOURCE",
    "RESOLVED",
]

MODEL_08_EVAL_PATH = OUTPUTS_DIR / "models" / "model_08_evaluation.json"


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def normalize_confidence(raw_conf: str | float | int) -> float:
    """Normalize VIIRS ('l'/'n'/'h') or MODIS (0..100) or [0..1] confidence to [0, 1]."""
    if isinstance(raw_conf, (int, float)):
        v = float(raw_conf)
        return max(0.0, min(1.0, v / 100.0 if v > 1.0 else v))
    s = str(raw_conf).strip().lower()
    if s in ("h", "high"):
        return 0.90
    if s in ("n", "nominal", "m", "medium"):
        return 0.65
    if s in ("l", "low"):
        return 0.30
    try:
        v = float(s)
        return max(0.0, min(1.0, v / 100.0 if v > 1.0 else v))
    except ValueError:
        return 0.40


@dataclass(frozen=True)
class RawHotspot:
    detection_id: str
    source: str
    latitude: float
    longitude: float
    observed_at: str
    confidence: float
    frp_mw: float | None = None
    is_simulation: bool = False
    note: str = ""


@dataclass
class VerifiedIncident:
    incident_id: str
    latitude: float
    longitude: float
    first_observed_at: str
    last_observed_at: str
    sources: list[str]
    detection_ids: list[str]
    detection_count: int
    max_confidence: float
    mean_confidence: float
    freshness_hours: float
    is_stale: bool
    is_simulation: bool
    verification_status: VerificationStatus


class FireDetectionVerifier:
    """Deduplicates, clusters, and verifies multi-source wildfire detections offline."""

    def __init__(self, cluster_radius_m: float = 1000.0) -> None:
        self.cluster_radius_m = float(cluster_radius_m)
        self._detections: list[RawHotspot] = []
        self._manual_status: dict[str, VerificationStatus] = {}

    def ingest(self, hotspot: RawHotspot) -> bool:
        """Add hotspot if not a duplicate (same source within 150 m and 15 min)."""
        t_new = self._parse_iso(hotspot.observed_at)
        for ex in self._detections:
            if ex.source == hotspot.source and _haversine_m(ex.latitude, ex.longitude, hotspot.latitude, hotspot.longitude) <= 150.0:
                t_ex = self._parse_iso(ex.observed_at)
                if t_new and t_ex and abs((t_new - t_ex).total_seconds()) <= 900.0:
                    return False
        self._detections.append(hotspot)
        return True

    def load_local_firms_csv(self, csv_path: Path | str | None = None) -> int:
        p = Path(csv_path) if csv_path else ROOT_DIR / "data" / "raw" / "nilgiris" / "firms_detections.csv"
        if not p.exists():
            return 0
        added = 0
        with p.open("r", encoding="utf-8") as fh:
            for idx, row in enumerate(csv.DictReader(fh)):
                if "latitude" not in row or "longitude" not in row:
                    continue
                acq_d = row.get("acq_date", "2026-01-01")
                acq_t = row.get("acq_time", "0000").zfill(4)
                iso = f"{acq_d}T{acq_t[:2]}:{acq_t[2:]}:00+00:00"
                sat = str(row.get("satellite", "VIIRS")).upper()
                hs = RawHotspot(
                    detection_id=f"FIRMS-{idx}",
                    source=f"NASA_FIRMS_{sat}",
                    latitude=float(row["latitude"]),
                    longitude=float(row["longitude"]),
                    observed_at=iso,
                    confidence=normalize_confidence(row.get("confidence", "nominal")),
                    frp_mw=float(row["frp"]) if row.get("frp") else None,
                    is_simulation=False,
                )
                if self.ingest(hs):
                    added += 1
        return added

    def set_authorised_status(self, incident_id: str, status: VerificationStatus) -> bool:
        incidents = self.cluster_and_verify()
        if not any(inc.incident_id == incident_id for inc in incidents):
            return False
        self._manual_status[incident_id] = status
        return True

    @staticmethod
    def _parse_iso(ts: str) -> datetime | None:
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    def cluster_and_verify(self, now_utc: datetime | None = None) -> list[VerifiedIncident]:
        ref_now = now_utc or datetime.now(timezone.utc)
        n = len(self._detections)
        if n == 0:
            return []

        visited = [False] * n
        clusters: list[list[RawHotspot]] = []
        for i in range(n):
            if visited[i]:
                continue
            queue = [i]
            visited[i] = True
            comp: list[RawHotspot] = []
            while queue:
                cur = queue.pop(0)
                comp.append(self._detections[cur])
                for j in range(n):
                    if not visited[j]:
                        d = _haversine_m(
                            self._detections[cur].latitude,
                            self._detections[cur].longitude,
                            self._detections[j].latitude,
                            self._detections[j].longitude,
                        )
                        if d <= self.cluster_radius_m:
                            visited[j] = True
                            queue.append(j)
            clusters.append(comp)

        out: list[VerifiedIncident] = []
        for cl in clusters:
            lat_c = sum(h.latitude for h in cl) / len(cl)
            lon_c = sum(h.longitude for h in cl) / len(cl)
            times = sorted(h.observed_at for h in cl)
            sources = sorted({h.source for h in cl})
            max_c = max(h.confidence for h in cl)
            mean_c = sum(h.confidence for h in cl) / len(cl)
            is_sim = any(h.is_simulation for h in cl)

            last_dt = self._parse_iso(times[-1]) or ref_now
            fresh_h = max(0.0, (ref_now - last_dt).total_seconds() / 3600.0)
            inc_id = f"INC-{round(lat_c * 1000)}_{round(lon_c * 1000)}"

            if inc_id in self._manual_status:
                status = self._manual_status[inc_id]
            elif len(sources) >= 2 or (len(cl) >= 2 and mean_c >= 0.60):
                # Multi-sensor or repeated high-confidence detections -> CORROBORATED_DETECTION (never auto-confirmed)
                status = "CORROBORATED_DETECTION"
            elif max_c >= 0.50:
                status = "POTENTIAL_DETECTION"
            else:
                status = "UNVERIFIED"

            out.append(
                VerifiedIncident(
                    incident_id=inc_id,
                    latitude=round(lat_c, 5),
                    longitude=round(lon_c, 5),
                    first_observed_at=times[0],
                    last_observed_at=times[-1],
                    sources=sources,
                    detection_ids=[h.detection_id for h in cl],
                    detection_count=len(cl),
                    max_confidence=round(max_c, 3),
                    mean_confidence=round(mean_c, 3),
                    freshness_hours=round(fresh_h, 2),
                    is_stale=fresh_h > 24.0,
                    is_simulation=is_sim,
                    verification_status=status,
                )
            )
        return out

    def snapshot(self) -> dict[str, Any]:
        incidents = self.cluster_and_verify()
        return {
            "model_id": "MODEL_08_DETECTION_VERIFICATION",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "raw_detection_count": len(self._detections),
            "incident_count": len(incidents),
            "local_firms_csv_present": (ROOT_DIR / "data" / "raw" / "nilgiris" / "firms_detections.csv").exists(),
            "incidents": [asdict(i) for i in incidents],
            "note": "Satellite hotspots are never automatically marked CONFIRMED_BY_AUTHORISED_SOURCE.",
        }


def run_model_08_validation(save_path: Path | str | None = MODEL_08_EVAL_PATH) -> dict[str, Any]:
    """Evaluate deduplication, spatial clustering, and verification state transitions."""
    v = FireDetectionVerifier(cluster_radius_m=1000.0)
    # 1. Duplicate VIIRS hotspot (same source, 50 m apart, 5 min apart -> deduplicated)
    assert v.ingest(RawHotspot("D1", "NASA_FIRMS_VIIRS", 11.3820, 76.7420, "2026-12-19T10:00:00+00:00", 0.90)) is True
    assert v.ingest(RawHotspot("D1-DUP", "NASA_FIRMS_VIIRS", 11.3823, 76.7421, "2026-12-19T10:05:00+00:00", 0.88)) is False

    # 2. Single low-confidence MODIS hotspot elsewhere -> UNVERIFIED
    assert v.ingest(RawHotspot("D2", "NASA_FIRMS_MODIS", 11.4500, 76.6200, "2026-12-19T10:05:00+00:00", 0.35)) is True

    # 3. Corroborating MODIS hotspot 400 m from D1 -> CORROBORATED_DETECTION (still not CONFIRMED)
    assert v.ingest(RawHotspot("D3", "NASA_FIRMS_MODIS", 11.3845, 76.7435, "2026-12-19T10:20:00+00:00", 0.75)) is True

    # 4. Demo simulation incident
    assert v.ingest(RawHotspot("DEMO-1", "DEMO_SIMULATION", 11.3530, 76.7959, "2026-12-19T10:30:00+00:00", 0.85, is_simulation=True)) is True

    snap = v.snapshot()
    report = {
        "model_id": "MODEL_08_DETECTION_VERIFICATION",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_ingested_after_dedup": snap["raw_detection_count"],
        "clustered_incidents": snap["incident_count"],
        "statuses": {inc["incident_id"]: inc["verification_status"] for inc in snap["incidents"]},
        "auto_confirmed_count": sum(1 for inc in snap["incidents"] if inc["verification_status"] == "CONFIRMED_BY_AUTHORISED_SOURCE"),
    }
    if save_path is not None:
        p = Path(save_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
