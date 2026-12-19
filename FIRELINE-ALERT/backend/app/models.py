"""Pydantic schemas for FIRELINE ALERT (Model 10 resilience & delivery tracking)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

SeverityLevel = Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
AlertStatus = Literal["ACTIVE", "ACKNOWLEDGED", "RESOLVED"]
DeliveryStatus = Literal["PENDING", "DELIVERED", "FAILED_RETRY_QUEUED"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AlertCreate(BaseModel):
    alert_id: str | None = Field(default=None, max_length=64)
    incident_id: str = Field(..., min_length=1, max_length=64)
    source: str = Field(default="FIRELINE_AI_SIM", min_length=1, max_length=64)
    simulation_mode: bool = True
    severity: SeverityLevel
    location_name: str = Field(..., min_length=1, max_length=160)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    affected_zone: str = Field(default="Nilgiris Monitoring Zone", min_length=1, max_length=160)
    message: str = Field(..., min_length=1, max_length=1000)
    detected_at: str | None = None
    status: AlertStatus = "ACTIVE"

    @field_validator("incident_id", "source", "location_name", "affected_zone", "message")
    @classmethod
    def _strip_non_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field must not be blank")
        return s

    def to_record(self) -> "AlertRecord":
        msg = self.message
        if self.simulation_mode and "DEMO" not in msg.upper() and "SIMULATION" not in msg.upper():
            msg = f"[DEMO / SIMULATION] {msg}"
        return AlertRecord(
            alert_id=(self.alert_id or f"ALT-{uuid4().hex[:12].upper()}"),
            incident_id=self.incident_id,
            source=self.source,
            simulation_mode=self.simulation_mode,
            severity=self.severity,
            location_name=self.location_name,
            latitude=round(float(self.latitude), 6),
            longitude=round(float(self.longitude), 6),
            affected_zone=self.affected_zone,
            message=msg,
            detected_at=self.detected_at or utc_now_iso(),
            status=self.status,
            delivery_status="PENDING",
            delivery_attempts=0,
            last_delivery_attempt_at=None,
            acknowledged_at=None,
        )


class AlertRecord(BaseModel):
    alert_id: str
    incident_id: str
    source: str
    simulation_mode: bool
    severity: SeverityLevel
    location_name: str
    latitude: float
    longitude: float
    affected_zone: str
    message: str
    detected_at: str
    status: AlertStatus
    delivery_status: DeliveryStatus = "PENDING"
    delivery_attempts: int = 0
    last_delivery_attempt_at: str | None = None
    acknowledged_at: str | None = None


class AlertCreateResponse(BaseModel):
    status: Literal["created", "duplicate_ignored"]
    duplicate: bool
    alert: AlertRecord


class DemoTriggerRequest(BaseModel):
    location_name: str = Field(default="Coonoor Ridge Sector B", min_length=1, max_length=160)
    severity: SeverityLevel = "HIGH"
    latitude: float = Field(default=11.353, ge=-90.0, le=90.0)
    longitude: float = Field(default=76.7959, ge=-180.0, le=180.0)
    affected_zone: str = Field(default="Ooty–Coonoor Corridor (6.4 km Grid)", min_length=1, max_length=160)
    message: str = Field(
        default="Simulated wildfire perimeter expansion detected near ridge vegetation.",
        min_length=1,
        max_length=1000,
    )
    incident_id: str | None = Field(default=None, max_length=64)
