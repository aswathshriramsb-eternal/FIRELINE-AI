"""FastAPI backend for FIRELINE ALERT — Dual Emergency Notification System (Operations + Community)."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware

from app.database import (
    acknowledge_alert,
    deactivate_community_subscription,
    export_db_snapshot,
    get_alert,
    get_incident,
    import_db_snapshot,
    init_db,
    insert_alert_if_new,
    list_alerts,
    list_audit_logs,
    list_community_alerts,
    list_community_subscriptions,
    list_deliveries,
    list_devices,
    list_incidents,
    list_ops_alerts,
    list_pending_alerts,
    list_pending_community_alerts,
    list_pending_ops_alerts,
    update_community_delivery,
    update_delivery_status,
    update_ops_delivery,
)
from app.fcm_service import is_fcm_configured
from app.geo_matching import load_nilgiris_localities
from app.models import (
    AcknowledgeRequest,
    AlertCreate,
    AlertCreateResponse,
    AlertRecord,
    AuditLogEntry,
    CommunityAlertRecord,
    CommunityApprovalRequest,
    CommunityProposalCreate,
    CommunitySubscriptionCreate,
    CommunitySubscriptionRecord,
    DeliveryRecord,
    DemoTriggerRequest,
    DeviceRecord,
    DeviceRegistrationRequest,
    IncidentCreate,
    IncidentRecord,
    OperationsAlertCreate,
    OperationsAlertRecord,
    utc_now_iso,
)
from app.security import (
    auth_is_enabled,
    public_warning_broadcast_enabled,
    verify_api_key,
    verify_device_registration_access,
    verify_operations_access,
)
from app.services import (
    CommunityNotificationService,
    IncidentService,
    OperationsNotificationService,
    RetryQueueService,
    register_device,
    unified_history,
)
from app.ws_manager import DualWebSocketHub


def _load_server_env() -> None:
    """Load .env from FIRELINE-ALERT/backend or repo root without overriding deployed host env vars."""
    backend_dir = Path(__file__).resolve().parents[1]
    repo_root = Path(__file__).resolve().parents[3]
    for env_path in (backend_dir / ".env", repo_root / ".env", repo_root / ".env.local"):
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
                v = v[1:-1]
            if k:
                os.environ.setdefault(k, v)


_load_server_env()

hub = DualWebSocketHub()
incident_service = IncidentService()
ops_service = OperationsNotificationService(hub)
community_service = CommunityNotificationService(hub)
retry_service = RetryQueueService(ops_service, community_service)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FIRELINE ALERT Dual Emergency Notification API",
    version="2.0.0",
    description=(
        "Dual-channel wildfire notification backend: System A (Internal Operations Alerts) "
        "and System B (Geographically Targeted Community Warnings with Human Authorisation)."
    ),
    lifespan=lifespan,
)

def _parse_alert_cors() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return ["*"]
    return [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]


app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_alert_cors(),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    init_db()
    ws_counts = hub.counts()
    return {
        "status": "ok",
        "service": "fireline-alert-dual-notification-backend",
        "version": "2.0.0",
        "ws_clients": ws_counts["total"],
        "ws_channels": ws_counts,
        "pending_queue_count": len(list_pending_alerts()),
        "pending_ops_count": len(list_pending_ops_alerts()),
        "pending_community_count": len(list_pending_community_alerts()),
        "fcm_configured": is_fcm_configured(),
        "public_warning_broadcast_enabled": public_warning_broadcast_enabled(),
        "auth_enabled": auth_is_enabled(),
        "timestamp": utc_now_iso(),
    }


# ---------------------------------------------------------------------------
# Shared Incident Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/incidents", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_incident(
    req: IncidentCreate,
    actor_role: str = Depends(verify_operations_access),
    x_operator_id: str = Header(default="fireline-sim"),
) -> dict[str, Any]:
    rec, created = incident_service.create_or_get(req, actor=x_operator_id, actor_role=actor_role)
    return {"created": created, "incident": rec.model_dump()}


@app.get("/api/incidents", response_model=list[IncidentRecord])
def get_incidents(limit: int = Query(default=200, ge=1, le=500)) -> list[IncidentRecord]:
    init_db()
    return list_incidents(limit=limit)


@app.get("/api/incidents/{incident_id}", response_model=IncidentRecord)
def get_incident_by_id(incident_id: str) -> IncidentRecord:
    init_db()
    rec = get_incident(incident_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return rec


# ---------------------------------------------------------------------------
# System A — Internal Operations Alerts
# ---------------------------------------------------------------------------

@app.post("/api/operations/alerts", response_model=dict[str, Any], status_code=status.HTTP_201_CREATED)
async def create_operations_alert(
    req: OperationsAlertCreate,
    actor_role: str = Depends(verify_operations_access),
    x_operator_id: str = Header(default="ops-dispatcher"),
) -> dict[str, Any]:
    rec, created = await ops_service.dispatch_alert(req, actor=x_operator_id, actor_role=actor_role)
    return {
        "status": "created" if created else "duplicate_ignored",
        "duplicate": not created,
        "alert": rec.model_dump(),
    }


@app.get("/api/operations/alerts", response_model=list[OperationsAlertRecord])
def get_operations_alerts(
    severity: str | None = Query(default=None),
    alert_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=200, ge=1, le=500),
) -> list[OperationsAlertRecord]:
    init_db()
    return list_ops_alerts(severity=severity, status=alert_status, limit=limit)


# ---------------------------------------------------------------------------
# System B — Public Community Subscriptions, Geo-Matching & Authorisation
# ---------------------------------------------------------------------------

@app.get("/api/community/localities")
def get_community_localities() -> dict[str, Any]:
    locs = load_nilgiris_localities()
    return {
        "count": len(locs),
        "source": "OpenStreetMap cached Nilgiris places (district_overview.json)",
        "localities": locs,
    }


@app.post("/api/community/subscriptions", response_model=CommunitySubscriptionRecord, status_code=status.HTTP_201_CREATED)
def create_community_subscription(req: CommunitySubscriptionCreate) -> CommunitySubscriptionRecord:
    return community_service.register_subscription(req)


@app.get("/api/community/subscriptions", response_model=list[CommunitySubscriptionRecord])
def get_community_subscriptions(active_only: bool = Query(default=True)) -> list[CommunitySubscriptionRecord]:
    init_db()
    return list_community_subscriptions(active_only=active_only)


@app.delete("/api/community/subscriptions/{subscription_id}")
def delete_community_subscription(subscription_id: str) -> dict[str, Any]:
    init_db()
    ok = deactivate_community_subscription(subscription_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Subscription {subscription_id} not found")
    return {"deactivated": True, "subscription_id": subscription_id}


@app.post("/api/community/proposals", response_model=CommunityAlertRecord, status_code=status.HTTP_201_CREATED)
def create_community_proposal(
    req: CommunityProposalCreate,
    actor_role: str = Depends(verify_operations_access),
) -> CommunityAlertRecord:
    return community_service.create_proposal(req, actor_role=actor_role)


@app.get("/api/community/alerts", response_model=list[CommunityAlertRecord])
def get_community_alerts(
    state: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
) -> list[CommunityAlertRecord]:
    init_db()
    return list_community_alerts(state=state, limit=limit)


@app.post("/api/community/alerts/{alert_id}/approve", response_model=CommunityAlertRecord)
async def approve_community_alert(
    alert_id: str,
    req: CommunityApprovalRequest,
    x_api_key: str | None = Header(default=None),
    x_approver_token: str | None = Header(default=None),
) -> CommunityAlertRecord:
    return await community_service.approve_and_dispatch(
        alert_id,
        req,
        x_api_key=x_api_key,
        x_approver_token=x_approver_token,
    )


@app.post("/api/community/alerts/{alert_id}/reject", response_model=CommunityAlertRecord)
async def reject_community_alert(
    alert_id: str,
    req: CommunityApprovalRequest,
    x_api_key: str | None = Header(default=None),
    x_approver_token: str | None = Header(default=None),
) -> CommunityAlertRecord:
    return await community_service.reject_proposal(
        alert_id,
        req,
        x_api_key=x_api_key,
        x_approver_token=x_approver_token,
    )


# ---------------------------------------------------------------------------
# Device Tokens, Unified History, Acknowledgements, Retries & Audit Log
# ---------------------------------------------------------------------------

@app.post("/api/devices/register", response_model=DeviceRecord, status_code=status.HTTP_201_CREATED)
def api_register_device(
    req: DeviceRegistrationRequest,
    _: None = Depends(verify_device_registration_access),
) -> DeviceRecord:
    return register_device(req)


@app.get("/api/devices", response_model=list[DeviceRecord])
def api_list_devices(audience: str | None = Query(default=None)) -> list[DeviceRecord]:
    init_db()
    return list_devices(audience=audience)


@app.get("/api/alerts/history")
def api_alerts_history(
    channel: str = Query(default="ALL"),
    severity: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
) -> dict[str, Any]:
    return unified_history(channel=channel, severity=severity, limit=limit)


@app.post("/api/alerts/{alert_id}/acknowledge")
async def ack_alert_unified(
    alert_id: str,
    body: AcknowledgeRequest | None = None,
    actor_role: str = Depends(verify_operations_access),
) -> dict[str, Any]:
    init_db()
    # Check System A operations alerts first, then legacy alerts table
    ops = [a for a in list_ops_alerts(limit=500) if a.alert_id == alert_id]
    if ops:
        req = body or AcknowledgeRequest()
        updated = await ops_service.acknowledge(alert_id, actor_id=req.actor_id, actor_role=actor_role)
        return updated.model_dump()
    rec = acknowledge_alert(alert_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    await hub.legacy.broadcast_event("ALERT_UPDATED", rec.model_dump())
    return rec.model_dump()


@app.post("/api/retry/process")
async def process_dual_retry_queue(_: str = Depends(verify_operations_access)) -> dict[str, int]:
    return await retry_service.process_retries()


@app.get("/api/deliveries", response_model=list[DeliveryRecord])
def api_list_deliveries(
    alert_id: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=500),
) -> list[DeliveryRecord]:
    init_db()
    return list_deliveries(alert_id=alert_id, limit=limit)


@app.get("/api/audit-logs", response_model=list[AuditLogEntry])
def api_list_audit_logs(limit: int = Query(default=200, ge=1, le=500)) -> list[AuditLogEntry]:
    init_db()
    return list_audit_logs(limit=limit)


# ---------------------------------------------------------------------------
# Legacy Model 10 Endpoints (100% preserved)
# ---------------------------------------------------------------------------

@app.post("/api/alerts", response_model=AlertCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(payload: AlertCreate, _: None = Depends(verify_api_key)) -> AlertCreateResponse:
    init_db()
    record = payload.to_record()
    saved, created = insert_alert_if_new(record)
    if not created:
        return AlertCreateResponse(status="duplicate_ignored", duplicate=True, alert=saved)

    sent = await hub.legacy.broadcast_event("NEW_ALERT", saved.model_dump())
    if sent > 0:
        saved = update_delivery_status(saved.alert_id, "DELIVERED", increment_attempt=True) or saved
    return AlertCreateResponse(status="created", duplicate=False, alert=saved)


@app.get("/api/alerts", response_model=list[AlertRecord])
def get_alerts(
    severity: str | None = Query(default=None),
    alert_status: str | None = Query(default=None, alias="status"),
    since: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
) -> list[AlertRecord]:
    init_db()
    return list_alerts(severity=severity, status=alert_status, since=since, limit=limit)


@app.get("/api/alerts/queue/pending", response_model=list[AlertRecord])
def get_pending_queue() -> list[AlertRecord]:
    init_db()
    return list_pending_alerts()


@app.post("/api/alerts/queue/retry")
async def retry_pending_queue(_: None = Depends(verify_api_key)) -> dict[str, int]:
    init_db()
    pending = list_pending_alerts()
    delivered = 0
    requeued = 0
    for item in pending:
        sent = await hub.legacy.broadcast_event("NEW_ALERT", item.model_dump())
        if sent > 0:
            update_delivery_status(item.alert_id, "DELIVERED", increment_attempt=True)
            delivered += 1
        else:
            update_delivery_status(item.alert_id, "FAILED_RETRY_QUEUED", increment_attempt=True)
            requeued += 1
    return {"checked": len(pending), "delivered": delivered, "requeued": requeued}


@app.get("/api/alerts/{alert_id}", response_model=AlertRecord)
def get_alert_by_id(alert_id: str) -> AlertRecord:
    init_db()
    rec = get_alert(alert_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    return rec


@app.post("/api/demo/trigger-alert", response_model=AlertCreateResponse, status_code=status.HTTP_201_CREATED)
async def trigger_demo_alert(req: DemoTriggerRequest | None = None) -> AlertCreateResponse:
    init_db()
    body = req or DemoTriggerRequest()
    inc_id = body.incident_id or f"DEMO-INC-{uuid4().hex[:8].upper()}"
    msg = body.message
    if "[DEMO / SIMULATION]" not in msg.upper() and "[DEMO SIMULATION]" not in msg.upper():
        msg = f"[DEMO / SIMULATION] {msg}"
    record = AlertCreate(
        incident_id=inc_id,
        source="DEMO_SIMULATION",
        simulation_mode=True,
        severity=body.severity,
        location_name=body.location_name,
        latitude=body.latitude,
        longitude=body.longitude,
        affected_zone=body.affected_zone,
        message=msg,
        status="ACTIVE",
    ).to_record()
    saved, created = insert_alert_if_new(record)
    if not created:
        return AlertCreateResponse(status="duplicate_ignored", duplicate=True, alert=saved)
    sent = await hub.legacy.broadcast_event("NEW_ALERT", saved.model_dump())
    if sent > 0:
        saved = update_delivery_status(saved.alert_id, "DELIVERED", increment_attempt=True) or saved
    return AlertCreateResponse(status="created", duplicate=False, alert=saved)


# ---------------------------------------------------------------------------
# Isolated WebSocket Channels (Legacy /ws/alerts, System A /ws/operations, System B /ws/community)
# ---------------------------------------------------------------------------

@app.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket, since: str | None = Query(default=None)) -> None:
    init_db()
    await hub.legacy.connect(websocket)
    try:
        for item in list_pending_alerts():
            await websocket.send_json({"type": "QUEUED_ALERT", "alert": item.model_dump()})
            update_delivery_status(item.alert_id, "DELIVERED", increment_attempt=True)
        if since:
            missed = list_alerts(since=since, limit=200)
            for item in reversed(missed):
                await websocket.send_json({"type": "SYNC_ALERT", "alert": item.model_dump()})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.legacy.disconnect(websocket)
    except Exception:
        hub.legacy.disconnect(websocket)


@app.websocket("/ws/operations")
async def ws_operations(websocket: WebSocket) -> None:
    init_db()
    await hub.operations.connect(websocket)
    try:
        for item in list_pending_ops_alerts():
            await websocket.send_json({"type": "QUEUED_OPS_ALERT", "channel": "OPERATIONS", "alert": item.model_dump()})
            update_ops_delivery(item.alert_id, "DELIVERED", ws_count=1, increment_attempt=True)
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.operations.disconnect(websocket)
    except Exception:
        hub.operations.disconnect(websocket)


@app.websocket("/ws/community")
async def ws_community(websocket: WebSocket) -> None:
    """Only human-approved community alerts are ever delivered on /ws/community."""
    init_db()
    await hub.community.connect(websocket)
    try:
        for item in list_pending_community_alerts():
            await websocket.send_json({"type": "QUEUED_COMMUNITY_ALERT", "channel": "COMMUNITY", "alert": item.model_dump()})
            update_community_delivery(item.alert_id, new_state="DISPATCHED", delivery_status="DELIVERED", ws_count=1)
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        hub.community.disconnect(websocket)
    except Exception:
        hub.community.disconnect(websocket)


@app.get("/api/admin/backup")
def backup_database(actor_role: str = Depends(verify_operations_access)) -> dict[str, Any]:
    _ = actor_role
    return export_db_snapshot()


@app.post("/api/admin/restore")
def restore_database(
    snapshot: dict[str, Any],
    actor_role: str = Depends(verify_operations_access),
) -> dict[str, Any]:
    _ = actor_role
    restored = import_db_snapshot(snapshot)
    return {"restored": restored, "timestamp": utc_now_iso()}
