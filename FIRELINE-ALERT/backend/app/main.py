"""FastAPI server for FIRELINE ALERT with store-and-forward queue, retries & optional API key auth."""
from __future__ import annotations

import hmac
import os
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware

from app.database import (
    acknowledge_alert,
    get_alert,
    init_db,
    insert_alert_if_new,
    list_alerts,
    list_pending_alerts,
    update_delivery_status,
)
from app.models import (
    AlertCreate,
    AlertCreateResponse,
    AlertRecord,
    DemoTriggerRequest,
    utc_now_iso,
)
from app.ws_manager import AlertWebSocketManager

ws_manager = AlertWebSocketManager()


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Enforce X-API-Key when FIRELINE_ALERT_API_KEY env var is configured (non-demo mode)."""
    expected = os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing X-API-Key")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="FIRELINE ALERT API",
    version="1.1.0",
    description="Standalone Wildfire Early Warning Backend with SQLite store-and-forward queue, retries, and WebSocket broadcast.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, object]:
    init_db()
    pending = len(list_pending_alerts())
    return {
        "status": "ok",
        "service": "fireline-alert-backend",
        "ws_clients": ws_manager.active_count,
        "pending_queue_count": pending,
        "auth_enabled": bool(os.environ.get("FIRELINE_ALERT_API_KEY", "").strip()),
        "timestamp": utc_now_iso(),
    }


@app.post("/api/alerts", response_model=AlertCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(payload: AlertCreate, _: None = Depends(verify_api_key)) -> AlertCreateResponse:
    init_db()
    record = payload.to_record()
    saved, created = insert_alert_if_new(record)
    if not created:
        return AlertCreateResponse(status="duplicate_ignored", duplicate=True, alert=saved)

    sent = await ws_manager.broadcast_event("NEW_ALERT", saved.model_dump())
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
        sent = await ws_manager.broadcast_event("NEW_ALERT", item.model_dump())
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


@app.post("/api/alerts/{alert_id}/acknowledge", response_model=AlertRecord)
async def ack_alert(alert_id: str, _: None = Depends(verify_api_key)) -> AlertRecord:
    init_db()
    rec = acknowledge_alert(alert_id)
    if rec is None:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    await ws_manager.broadcast_event("ALERT_UPDATED", rec.model_dump())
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
    sent = await ws_manager.broadcast_event("NEW_ALERT", saved.model_dump())
    if sent > 0:
        saved = update_delivery_status(saved.alert_id, "DELIVERED", increment_attempt=True) or saved
    return AlertCreateResponse(status="created", duplicate=False, alert=saved)


@app.websocket("/ws/alerts")
async def alerts_websocket(ws: WebSocket, since: str | None = Query(default=None)) -> None:
    init_db()
    await ws_manager.connect(ws)
    try:
        for pending_item in list_pending_alerts(limit=100):
            await ws.send_json({"type": "QUEUED_ALERT", "alert": pending_item.model_dump()})
            update_delivery_status(pending_item.alert_id, "DELIVERED", increment_attempt=True)

        if since:
            missed = list_alerts(since=since, limit=100)
            for item in reversed(missed):
                await ws.send_json({"type": "MISSED_ALERT", "alert": item.model_dump()})
        while True:
            msg = await ws.receive_text()
            if msg.strip().lower() == "ping":
                await ws.send_json({"type": "PONG", "timestamp": utc_now_iso()})
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)
