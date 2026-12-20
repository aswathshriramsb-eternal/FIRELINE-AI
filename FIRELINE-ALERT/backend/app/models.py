"""Pydantic schemas for FIRELINE ALERT Dual Emergency Notification System (System A Ops & System B Community)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

SeverityLevel = Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]
AlertStatus = Literal["ACTIVE", "ACKNOWLEDGED", "RESOLVED"]
DeliveryStatus = Literal["PENDING", "DELIVERED", "FAILED_RETRY_QUEUED"]
ChannelScope = Literal["OPERATIONS", "COMMUNITY"]
EventType = Literal[
    "FIRE_IGNITION",
    "SPREAD_FORECAST",
    "HIGH_RISK_PREDICTION",
    "CONTAINMENT_UPDATE",
    "SMOKE_PLUME",
    "EVACUATION_ROUTE_EXPOSURE",
    "MANUAL_DEMO",
    "COMMUNITY_ADVISORY",
]
OperationsRole = Literal[
    "CONTROL_ROOM_OPERATOR",
    "INCIDENT_MANAGER",
    "RESPONSE_TEAM",
    "DEMO_FIRE_UNIT",
    "AUTHORISED_DUTY_OFFICER",
]
CommunityAlertState = Literal["PROPOSED", "APPROVED", "REJECTED", "DISPATCHED"]
TransportType = Literal["WEBSOCKET", "FCM", "BROWSER"]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_demo_banner(text: str, simulation_mode: bool, lang: str = "en") -> str:
    """Prefix DEMO / SIMULATION notice when simulation_mode=True so simulated alerts are never mistaken for real."""
    clean = text.strip()
    if not simulation_mode:
        return clean
    upper = clean.upper()
    if lang == "ta":
        if "மாதிரி" in clean or "DEMO" in upper or "SIMULATION" in upper:
            return clean
        return f"[DEMO / SIMULATION · மாதிரி எச்சரிக்கை] {clean}"
    if "DEMO" in upper or "SIMULATION" in upper:
        return clean
    return f"[DEMO / SIMULATION] {clean}"


# ---------------------------------------------------------------------------
# Legacy Model 10 Schemas (preserved 100% for backward compatibility)
# ---------------------------------------------------------------------------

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
            message=ensure_demo_banner(self.message, self.simulation_mode),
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


# ---------------------------------------------------------------------------
# Shared Incident Database Schemas
# ---------------------------------------------------------------------------

class ImpactBBox(BaseModel):
    min_lat: float = Field(..., ge=-90.0, le=90.0)
    max_lat: float = Field(..., ge=-90.0, le=90.0)
    min_lon: float = Field(..., ge=-180.0, le=180.0)
    max_lon: float = Field(..., ge=-180.0, le=180.0)


class IncidentCreate(BaseModel):
    incident_id: str | None = Field(default=None, max_length=64)
    event_type: EventType = "FIRE_IGNITION"
    source: str = Field(default="FIRELINE_AI_SIM", min_length=1, max_length=64)
    simulation_mode: bool = True
    is_verified_observation: bool = False
    is_ml_prediction_only: bool = False
    severity: SeverityLevel = "HIGH"
    location_name: str = Field(..., min_length=1, max_length=160)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    impact_radius_km: float = Field(default=2.0, gt=0.05, le=50.0)
    impact_bbox: ImpactBBox | None = None
    affected_zone: str = Field(default="Ooty–Coonoor 6.4 km Twin Grid", min_length=1, max_length=160)
    affected_settlements: list[str] = Field(default_factory=list)
    summary: str = Field(..., min_length=1, max_length=1000)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source", "location_name", "affected_zone", "summary")
    @classmethod
    def _clean(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field must not be blank")
        return s


class IncidentRecord(BaseModel):
    incident_id: str
    event_type: EventType
    source: str
    simulation_mode: bool
    is_verified_observation: bool
    is_ml_prediction_only: bool
    severity: SeverityLevel
    location_name: str
    latitude: float
    longitude: float
    impact_radius_km: float
    impact_bbox: ImpactBBox | None = None
    affected_zone: str
    affected_settlements: list[str] = Field(default_factory=list)
    summary: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str


# ---------------------------------------------------------------------------
# System A — Internal Operations Alerts
# ---------------------------------------------------------------------------

class OperationsAlertCreate(BaseModel):
    alert_id: str | None = Field(default=None, max_length=64)
    incident_id: str = Field(..., min_length=1, max_length=64)
    event_type: EventType = "FIRE_IGNITION"
    severity: SeverityLevel = "HIGH"
    location_name: str = Field(..., min_length=1, max_length=160)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    affected_zone: str = Field(default="Ooty–Coonoor 6.4 km Twin Grid", min_length=1, max_length=160)
    source: str = Field(default="FIRELINE_AI_SIM", min_length=1, max_length=64)
    simulation_mode: bool = True
    target_roles: list[OperationsRole] = Field(
        default_factory=lambda: ["CONTROL_ROOM_OPERATOR", "INCIDENT_MANAGER", "RESPONSE_TEAM", "DEMO_FIRE_UNIT"]
    )
    message_en: str = Field(..., min_length=1, max_length=1000)
    message_ta: str | None = Field(default=None, max_length=1000)
    timestamp: str | None = None


class OperationsAlertRecord(BaseModel):
    alert_id: str
    incident_id: str
    channel: Literal["OPERATIONS"] = "OPERATIONS"
    event_type: EventType
    severity: SeverityLevel
    timestamp: str
    location_name: str
    latitude: float
    longitude: float
    affected_zone: str
    source: str
    simulation_mode: bool
    target_roles: list[str]
    title_en: str
    title_ta: str
    message_en: str
    message_ta: str
    status: AlertStatus = "ACTIVE"
    delivery_status: DeliveryStatus = "PENDING"
    delivery_attempts: int = 0
    ws_delivered_count: int = 0
    fcm_sent_count: int = 0
    fcm_failed_count: int = 0
    last_delivery_attempt_at: str | None = None
    acknowledged_at: str | None = None
    acknowledged_by: str | None = None


class AcknowledgeRequest(BaseModel):
    actor_id: str = Field(default="ops-operator", min_length=1, max_length=80)
    actor_role: OperationsRole = "CONTROL_ROOM_OPERATOR"
    note: str = Field(default="", max_length=300)


# ---------------------------------------------------------------------------
# System B — Public Community Subscriptions, Geo-Matching & Authorisation
# ---------------------------------------------------------------------------

class CommunitySubscriptionCreate(BaseModel):
    subscription_id: str | None = Field(default=None, max_length=64)
    subscriber_label: str = Field(..., min_length=1, max_length=100)
    locality_name: str = Field(..., min_length=1, max_length=160)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_km: float = Field(default=2.0, gt=0.1, le=25.0)
    language_pref: Literal["en", "ta", "both"] = "both"
    location_consent_granted: bool = False
    delivery_channel: Literal["FCM", "WEBSOCKET", "BROWSER"] = "FCM"
    device_id: str | None = Field(default=None, max_length=120)

    @field_validator("subscriber_label", "locality_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field must not be blank")
        return s


class CommunitySubscriptionRecord(BaseModel):
    subscription_id: str
    subscriber_label: str
    locality_name: str
    latitude: float
    longitude: float
    radius_km: float
    language_pref: Literal["en", "ta", "both"]
    location_consent_granted: bool
    delivery_channel: Literal["FCM", "WEBSOCKET", "BROWSER"]
    device_id: str | None = None
    active: bool = True
    created_at: str


class MatchedSubscriptionInfo(BaseModel):
    subscription_id: str
    subscriber_label: str
    locality_name: str
    distance_km: float
    incident_radius_km: float
    subscription_radius_km: float
    bbox_intersect: bool
    reason: str
    language_pref: str
    delivery_channel: str
    device_id: str | None = None


class CommunityProposalCreate(BaseModel):
    alert_id: str | None = Field(default=None, max_length=64)
    incident_id: str = Field(..., min_length=1, max_length=64)
    severity: SeverityLevel = "HIGH"
    title_en: str | None = Field(default=None, max_length=200)
    title_ta: str | None = Field(default=None, max_length=200)
    message_en: str = Field(..., min_length=1, max_length=1000)
    message_ta: str | None = Field(default=None, max_length=1000)
    proposed_by: str = Field(default="fireline-operator", min_length=1, max_length=80)
    simulation_mode: bool = True
    source: str = Field(default="FIRELINE_AI_SIM", min_length=1, max_length=64)


class CommunityApprovalRequest(BaseModel):
    approver_id: str = Field(..., min_length=1, max_length=80)
    approver_role: OperationsRole
    approval_note: str = Field(default="", max_length=300)
    real_public_broadcast_requested: bool = False


class CommunityAlertRecord(BaseModel):
    alert_id: str
    incident_id: str
    channel: Literal["COMMUNITY"] = "COMMUNITY"
    state: CommunityAlertState = "PROPOSED"
    severity: SeverityLevel
    location_name: str
    latitude: float
    longitude: float
    impact_radius_km: float
    source: str
    simulation_mode: bool
    is_ml_prediction_only: bool = False
    public_broadcast_enabled: bool = False
    title_en: str
    title_ta: str
    message_en: str
    message_ta: str
    affected_settlements: list[str] = Field(default_factory=list)
    matched_subscriptions: list[MatchedSubscriptionInfo] = Field(default_factory=list)
    matched_count: int = 0
    proposed_by: str
    proposed_at: str
    approved_by: str | None = None
    approved_role: str | None = None
    approved_at: str | None = None
    approval_note: str | None = None
    delivery_status: DeliveryStatus = "PENDING"
    delivery_attempts: int = 0
    ws_delivered_count: int = 0
    fcm_sent_count: int = 0
    fcm_failed_count: int = 0
    last_delivery_attempt_at: str | None = None


# ---------------------------------------------------------------------------
# Device Tokens, Delivery Tracking & Audit Logging
# ---------------------------------------------------------------------------

class DeviceRegistrationRequest(BaseModel):
    device_id: str = Field(..., min_length=3, max_length=120)
    fcm_token: str | None = Field(default=None, max_length=512)
    platform: Literal["android", "web"] = "android"
    audience: ChannelScope = "OPERATIONS"
    role_or_locality: str = Field(default="CONTROL_ROOM_OPERATOR", min_length=1, max_length=120)
    language_pref: Literal["en", "ta", "both"] = "en"
    consent_granted: bool = True


class DeviceRecord(BaseModel):
    device_id: str
    token_masked: str
    has_fcm_token: bool
    platform: Literal["android", "web"]
    audience: ChannelScope
    role_or_locality: str
    language_pref: str
    consent_granted: bool
    updated_at: str


class DeliveryRecord(BaseModel):
    delivery_id: str
    alert_id: str
    incident_id: str
    channel_scope: ChannelScope
    transport: TransportType
    recipient_ref: str
    status: Literal["SENT", "QUEUED_RETRY", "FAILED_PERMANENT", "NOT_CONFIGURED"]
    attempt_count: int
    error_detail: str | None = None
    attempted_at: str


class AuditLogEntry(BaseModel):
    audit_id: str
    actor: str
    actor_role: str
    action: str
    target_id: str
    detail: str
    created_at: str
