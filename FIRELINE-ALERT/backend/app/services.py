"""Service layer for FIRELINE ALERT Dual Notification Architecture (System A Ops & System B Community)."""
from __future__ import annotations

from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status

from app.database import (
    acknowledge_ops_alert,
    append_audit_log,
    deactivate_community_subscription,
    get_community_alert,
    get_incident,
    get_raw_fcm_tokens_for_audience,
    init_db,
    insert_alert_if_new,
    insert_community_alert,
    insert_ops_alert_if_new,
    list_alerts,
    list_community_alerts,
    list_community_subscriptions,
    list_ops_alerts,
    list_pending_community_alerts,
    list_pending_ops_alerts,
    record_delivery,
    save_community_subscription,
    update_community_alert_approval,
    update_community_delivery,
    update_delivery_status,
    update_ops_delivery,
    upsert_device_token,
    upsert_incident,
)
from app.fcm_service import fcm_client, is_fcm_configured
from app.geo_matching import find_settlements_within_impact, match_community_subscriptions
from app.models import (
    AlertCreate,
    AlertRecord,
    CommunityAlertRecord,
    CommunityApprovalRequest,
    CommunityProposalCreate,
    CommunitySubscriptionCreate,
    CommunitySubscriptionRecord,
    DeviceRecord,
    DeviceRegistrationRequest,
    IncidentCreate,
    IncidentRecord,
    OperationsAlertCreate,
    OperationsAlertRecord,
    ensure_demo_banner,
    utc_now_iso,
)
from app.security import public_warning_broadcast_enabled, verify_approver_access
from app.ws_manager import DualWebSocketHub

TAMIL_SEVERITY = {
    "CRITICAL": "மிக அவசரம் (CRITICAL)",
    "HIGH": "உயர் எச்சரிக்கை (HIGH)",
    "MODERATE": "மிதமான எச்சரிக்கை (MODERATE)",
    "LOW": "குறைந்த எச்சரிக்கை (LOW)",
}

TAMIL_EVENT = {
    "FIRE_IGNITION": "காட்டுத்தீ பற்றுதல்",
    "SPREAD_FORECAST": "தீ பரவல் கணிப்பு",
    "HIGH_RISK_PREDICTION": "உயர் அபாய கணிப்பு",
    "CONTAINMENT_UPDATE": "கட்டுப்பாட்டு நிலை",
    "SMOKE_PLUME": "புகை பரவல்",
    "EVACUATION_ROUTE_EXPOSURE": "வெளியேற்றப் பாதை அபாயம்",
    "MANUAL_DEMO": "மாதிரி ஒத்திகை",
    "COMMUNITY_ADVISORY": "சமூக முன்னெச்சரிக்கை",
}


def build_bilingual_ops_copy(req: OperationsAlertCreate) -> tuple[str, str, str, str]:
    prefix = "[DEMO / SIMULATION] " if req.simulation_mode else ""
    title_en = f"{prefix}{req.severity} OPS ALERT · {req.event_type} — {req.location_name}"
    sev_ta = TAMIL_SEVERITY.get(req.severity, req.severity)
    evt_ta = TAMIL_EVENT.get(req.event_type, req.event_type)
    title_ta = (
        f"[மாதிரி / ஒத்திகை] {sev_ta} · {evt_ta} — {req.location_name}"
        if req.simulation_mode
        else f"{sev_ta} · {evt_ta} — {req.location_name}"
    )
    msg_en = ensure_demo_banner(req.message_en, req.simulation_mode, lang="en")
    raw_ta = req.message_ta or (
        f"{req.location_name} ({req.affected_zone}) பகுதியில் {evt_ta} கண்டறியப்பட்டுள்ளது. "
        f"மூலம்: {req.source}. செயல்பாட்டுக் குழு உடனடி ஆய்வு செய்யவும்."
    )
    msg_ta = ensure_demo_banner(raw_ta, req.simulation_mode, lang="ta")
    return title_en, title_ta, msg_en, msg_ta


def build_bilingual_community_copy(
    req: CommunityProposalCreate,
    location_name: str,
    affected_settlements: list[str],
) -> tuple[str, str, str, str]:
    prefix_en = "[DEMO / SIMULATION] " if req.simulation_mode else ""
    title_en = ensure_demo_banner(
        req.title_en or f"{prefix_en}{req.severity} Community Wildfire Advisory — {location_name}",
        req.simulation_mode,
        lang="en",
    )
    sev_ta = TAMIL_SEVERITY.get(req.severity, req.severity)
    title_ta = ensure_demo_banner(
        req.title_ta or f"{sev_ta} சமூக காட்டுத்தீ முன்னெச்சரிக்கை — {location_name}",
        req.simulation_mode,
        lang="ta",
    )
    msg_en = ensure_demo_banner(req.message_en, req.simulation_mode, lang="en")
    areas_ta = ", ".join(affected_settlements[:5]) if affected_settlements else location_name
    raw_ta = req.message_ta or (
        f"{areas_ta} அருகே காட்டுத்தீ அபாயம் கணிக்கப்பட்டுள்ளது. "
        f"அதிகாரப்பூர்வ வழிகாட்டுதல்களைப் பின்பற்றி எச்சரிக்கையாக இருக்கவும்."
    )
    msg_ta = ensure_demo_banner(raw_ta, req.simulation_mode, lang="ta")
    return title_en, title_ta, msg_en, msg_ta


class IncidentService:
    def create_or_get(self, req: IncidentCreate, actor: str = "system", actor_role: str = "SYSTEM") -> tuple[IncidentRecord, bool]:
        init_db()
        inc_id = req.incident_id or f"INC-{uuid4().hex[:10].upper()}"
        settlements = req.affected_settlements or find_settlements_within_impact(
            req.latitude,
            req.longitude,
            req.impact_radius_km,
            req.impact_bbox,
        )
        record = IncidentRecord(
            incident_id=inc_id,
            event_type=req.event_type,
            source=req.source,
            simulation_mode=req.simulation_mode,
            is_verified_observation=req.is_verified_observation,
            is_ml_prediction_only=req.is_ml_prediction_only,
            severity=req.severity,
            location_name=req.location_name,
            latitude=round(float(req.latitude), 6),
            longitude=round(float(req.longitude), 6),
            impact_radius_km=round(float(req.impact_radius_km), 3),
            impact_bbox=req.impact_bbox,
            affected_zone=req.affected_zone,
            affected_settlements=settlements,
            summary=ensure_demo_banner(req.summary, req.simulation_mode, lang="en"),
            metadata=req.metadata,
            created_at=utc_now_iso(),
        )
        saved, created = upsert_incident(record)
        if created:
            append_audit_log(
                actor=actor,
                actor_role=actor_role,
                action="INCIDENT_CREATED",
                target_id=saved.incident_id,
                detail=f"{saved.event_type} ({saved.severity}) at {saved.location_name}; settlements={len(saved.affected_settlements)}",
            )
        return saved, created


class OperationsNotificationService:
    def __init__(self, hub: DualWebSocketHub) -> None:
        self.hub = hub

    async def dispatch_alert(self, req: OperationsAlertCreate, actor: str = "ops-system", actor_role: str = "SYSTEM") -> tuple[OperationsAlertRecord, bool]:
        init_db()
        # Ensure parent incident exists in shared DB
        if get_incident(req.incident_id) is None:
            IncidentService().create_or_get(
                IncidentCreate(
                    incident_id=req.incident_id,
                    event_type=req.event_type,
                    source=req.source,
                    simulation_mode=req.simulation_mode,
                    is_verified_observation=not req.simulation_mode,
                    is_ml_prediction_only=req.event_type in ("SPREAD_FORECAST", "HIGH_RISK_PREDICTION"),
                    severity=req.severity,
                    location_name=req.location_name,
                    latitude=req.latitude,
                    longitude=req.longitude,
                    affected_zone=req.affected_zone,
                    summary=req.message_en,
                ),
                actor=actor,
                actor_role=actor_role,
            )

        title_en, title_ta, msg_en, msg_ta = build_bilingual_ops_copy(req)
        rec = OperationsAlertRecord(
            alert_id=req.alert_id or f"OPS-{uuid4().hex[:10].upper()}",
            incident_id=req.incident_id,
            event_type=req.event_type,
            severity=req.severity,
            timestamp=req.timestamp or utc_now_iso(),
            location_name=req.location_name,
            latitude=round(float(req.latitude), 6),
            longitude=round(float(req.longitude), 6),
            affected_zone=req.affected_zone,
            source=req.source,
            simulation_mode=req.simulation_mode,
            target_roles=list(req.target_roles),
            title_en=title_en,
            title_ta=title_ta,
            message_en=msg_en,
            message_ta=msg_ta,
        )
        saved, created = insert_ops_alert_if_new(rec)
        if not created:
            return saved, False

        # Also mirror into legacy Model 10 table so legacy Android / WS clients stay synchronized
        legacy_rec = AlertCreate(
            alert_id=saved.alert_id,
            incident_id=saved.incident_id,
            source=saved.source,
            simulation_mode=saved.simulation_mode,
            severity=saved.severity,
            location_name=saved.location_name,
            latitude=saved.latitude,
            longitude=saved.longitude,
            affected_zone=saved.affected_zone,
            message=saved.message_en,
            detected_at=saved.timestamp,
        ).to_record()
        insert_alert_if_new(legacy_rec)

        saved = await self._attempt_delivery(saved, attempt_num=1)
        append_audit_log(
            actor=actor,
            actor_role=actor_role,
            action="OPS_ALERT_DISPATCHED",
            target_id=saved.alert_id,
            detail=f"incident={saved.incident_id} delivery={saved.delivery_status} ws={saved.ws_delivered_count} fcm={saved.fcm_sent_count}",
        )
        return saved, True

    async def _attempt_delivery(self, rec: OperationsAlertRecord, attempt_num: int) -> OperationsAlertRecord:
        payload = rec.model_dump()
        ws_ops = await self.hub.operations.broadcast_event("OPS_ALERT", payload)
        # Mirror legacy /ws/alerts for existing Android app compatibility
        ws_leg = await self.hub.legacy.broadcast_event(
            "NEW_ALERT",
            {
                "alert_id": rec.alert_id,
                "incident_id": rec.incident_id,
                "source": rec.source,
                "simulation_mode": rec.simulation_mode,
                "severity": rec.severity,
                "location_name": rec.location_name,
                "latitude": rec.latitude,
                "longitude": rec.longitude,
                "affected_zone": rec.affected_zone,
                "message": rec.message_en,
                "detected_at": rec.timestamp,
                "status": rec.status,
                "channel": "OPERATIONS",
                "event_type": rec.event_type,
                "title_en": rec.title_en,
                "title_ta": rec.title_ta,
                "message_ta": rec.message_ta,
            },
        )
        ws_total = ws_ops + ws_leg
        if ws_total > 0:
            record_delivery(rec.alert_id, rec.incident_id, "OPERATIONS", "WEBSOCKET", f"{ws_total}_clients", "SENT", attempt_num)

        fcm_sent = 0
        fcm_failed = 0
        ops_devices = get_raw_fcm_tokens_for_audience("OPERATIONS")
        for dev in ops_devices:
            lang = dev.get("language_pref", "en")
            title = rec.title_ta if lang == "ta" else rec.title_en
            body = rec.message_ta if lang == "ta" else rec.message_en
            res = fcm_client.send_to_token(
                fcm_token=dev["fcm_token"],
                title=title,
                body=body,
                data={
                    "channel": "OPERATIONS",
                    "alert_id": rec.alert_id,
                    "incident_id": rec.incident_id,
                    "event_type": rec.event_type,
                    "severity": rec.severity,
                    "location_name": rec.location_name,
                    "latitude": str(rec.latitude),
                    "longitude": str(rec.longitude),
                    "simulation_mode": str(rec.simulation_mode).lower(),
                    "title_en": rec.title_en,
                    "title_ta": rec.title_ta,
                    "message_en": rec.message_en,
                    "message_ta": rec.message_ta,
                },
                android_channel_id="fireline_ops_critical" if rec.severity in ("CRITICAL", "HIGH") else "fireline_ops_standard",
                high_priority=rec.severity in ("CRITICAL", "HIGH"),
            )
            record_delivery(rec.alert_id, rec.incident_id, "OPERATIONS", "FCM", dev["device_id"], res.status, attempt_num, res.detail)
            if res.sent:
                fcm_sent += 1
            elif res.retryable:
                fcm_failed += 1

        if ws_total > 0 or fcm_sent > 0:
            status_val = "DELIVERED"
            update_delivery_status(rec.alert_id, "DELIVERED", increment_attempt=True)
        elif attempt_num > 1 or fcm_failed > 0:
            status_val = "FAILED_RETRY_QUEUED"
            update_delivery_status(rec.alert_id, "FAILED_RETRY_QUEUED", increment_attempt=True)
        else:
            status_val = "PENDING"

        updated = update_ops_delivery(
            rec.alert_id,
            delivery_status=status_val,  # type: ignore[arg-type]
            ws_count=ws_total,
            fcm_sent=fcm_sent,
            fcm_failed=fcm_failed,
            increment_attempt=(ws_total > 0 or fcm_sent > 0 or fcm_failed > 0 or attempt_num > 1),
        )
        return updated or rec

    async def acknowledge(self, alert_id: str, actor_id: str, actor_role: str) -> OperationsAlertRecord:
        init_db()
        rec = acknowledge_ops_alert(alert_id, actor_id=actor_id)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Operations alert {alert_id} not found")
        append_audit_log(actor_id, actor_role, "OPS_ALERT_ACKNOWLEDGED", alert_id, f"incident={rec.incident_id}")
        await self.hub.operations.broadcast_event("OPS_ALERT_UPDATED", rec.model_dump())
        await self.hub.legacy.broadcast_event("ALERT_UPDATED", {"alert_id": rec.alert_id, "incident_id": rec.incident_id, "status": "ACKNOWLEDGED"})
        return rec


class CommunityNotificationService:
    def __init__(self, hub: DualWebSocketHub) -> None:
        self.hub = hub

    def register_subscription(self, req: CommunitySubscriptionCreate) -> CommunitySubscriptionRecord:
        init_db()
        if not req.location_consent_granted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Explicit location/area subscription consent (location_consent_granted=true) is required.",
            )
        rec = CommunitySubscriptionRecord(
            subscription_id=req.subscription_id or f"SUB-{uuid4().hex[:10].upper()}",
            subscriber_label=req.subscriber_label,
            locality_name=req.locality_name,
            latitude=round(float(req.latitude), 6),
            longitude=round(float(req.longitude), 6),
            radius_km=round(float(req.radius_km), 2),
            language_pref=req.language_pref,
            location_consent_granted=req.location_consent_granted,
            delivery_channel=req.delivery_channel,
            device_id=req.device_id,
            active=True,
            created_at=utc_now_iso(),
        )
        save_community_subscription(rec)
        append_audit_log(
            actor=req.subscriber_label,
            actor_role="COMMUNITY_SUBSCRIBER",
            action="COMMUNITY_SUBSCRIPTION_CREATED",
            target_id=rec.subscription_id,
            detail=f"locality={rec.locality_name} radius_km={rec.radius_km} channel={rec.delivery_channel}",
        )
        return rec

    def create_proposal(self, req: CommunityProposalCreate, actor_role: str = "CONTROL_ROOM_OPERATOR") -> CommunityAlertRecord:
        init_db()
        incident = get_incident(req.incident_id)
        if incident is None:
            raise HTTPException(status_code=404, detail=f"Shared incident '{req.incident_id}' not found. Create incident first via POST /api/incidents.")

        subs = list_community_subscriptions(active_only=True)
        matched = match_community_subscriptions(incident, subs)
        title_en, title_ta, msg_en, msg_ta = build_bilingual_community_copy(
            req,
            location_name=incident.location_name,
            affected_settlements=incident.affected_settlements,
        )
        sim_mode = bool(req.simulation_mode or incident.simulation_mode or incident.is_ml_prediction_only)
        rec = CommunityAlertRecord(
            alert_id=req.alert_id or f"COM-{uuid4().hex[:10].upper()}",
            incident_id=incident.incident_id,
            state="PROPOSED",
            severity=req.severity,
            location_name=incident.location_name,
            latitude=incident.latitude,
            longitude=incident.longitude,
            impact_radius_km=incident.impact_radius_km,
            source=req.source,
            simulation_mode=sim_mode,
            is_ml_prediction_only=incident.is_ml_prediction_only,
            public_broadcast_enabled=False,
            title_en=title_en,
            title_ta=title_ta,
            message_en=msg_en,
            message_ta=msg_ta,
            affected_settlements=incident.affected_settlements,
            matched_subscriptions=matched,
            matched_count=len(matched),
            proposed_by=req.proposed_by,
            proposed_at=utc_now_iso(),
        )
        insert_community_alert(rec)
        append_audit_log(
            actor=req.proposed_by,
            actor_role=actor_role,
            action="COMMUNITY_PROPOSAL_CREATED",
            target_id=rec.alert_id,
            detail=f"incident={rec.incident_id} matched_subs={rec.matched_count} ml_only={rec.is_ml_prediction_only} state=PROPOSED",
        )
        return rec

    async def approve_and_dispatch(
        self,
        alert_id: str,
        req: CommunityApprovalRequest,
        x_api_key: str | None = None,
        x_approver_token: str | None = None,
    ) -> CommunityAlertRecord:
        init_db()
        role = verify_approver_access(req.approver_role, x_api_key=x_api_key, x_approver_token=x_approver_token)
        rec = get_community_alert(alert_id)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Community alert proposal '{alert_id}' not found.")
        if rec.state in ("REJECTED", "DISPATCHED"):
            raise HTTPException(status_code=409, detail=f"Community alert '{alert_id}' is already {rec.state}.")

        incident = get_incident(rec.incident_id)
        if req.real_public_broadcast_requested:
            if rec.simulation_mode or rec.is_ml_prediction_only or (incident and not incident.is_verified_observation):
                raise HTTPException(
                    status_code=403,
                    detail="Safety gate: Unverified ML predictions or simulation incidents cannot be distributed as real public warnings.",
                )
            if not public_warning_broadcast_enabled():
                raise HTTPException(
                    status_code=403,
                    detail="Real public-warning distribution is disabled unless authorised authority config (FIRELINE_PUBLIC_WARNING_AUTHORISED + FIRELINE_PUBLIC_AUTHORITY_TOKEN) is enabled.",
                )

        public_enabled = bool(req.real_public_broadcast_requested and public_warning_broadcast_enabled())
        approved = update_community_alert_approval(
            alert_id=alert_id,
            new_state="APPROVED",
            approver_id=req.approver_id,
            approver_role=role,
            note=req.approval_note,
            public_broadcast_enabled=public_enabled,
        )
        assert approved is not None
        append_audit_log(
            actor=req.approver_id,
            actor_role=role,
            action="COMMUNITY_ALERT_APPROVED",
            target_id=alert_id,
            detail=f"incident={approved.incident_id} public_broadcast={public_enabled} matched={approved.matched_count}",
        )
        return await self._dispatch_approved(approved, attempt_num=1)

    async def reject_proposal(
        self,
        alert_id: str,
        req: CommunityApprovalRequest,
        x_api_key: str | None = None,
        x_approver_token: str | None = None,
    ) -> CommunityAlertRecord:
        init_db()
        role = verify_approver_access(req.approver_role, x_api_key=x_api_key, x_approver_token=x_approver_token)
        rec = get_community_alert(alert_id)
        if rec is None:
            raise HTTPException(status_code=404, detail=f"Community alert proposal '{alert_id}' not found.")
        if rec.state == "DISPATCHED":
            raise HTTPException(status_code=409, detail="Cannot reject an already dispatched community alert.")
        rejected = update_community_alert_approval(
            alert_id=alert_id,
            new_state="REJECTED",
            approver_id=req.approver_id,
            approver_role=role,
            note=req.approval_note or "Rejected during human authorisation review.",
            public_broadcast_enabled=False,
        )
        assert rejected is not None
        append_audit_log(
            actor=req.approver_id,
            actor_role=role,
            action="COMMUNITY_ALERT_REJECTED",
            target_id=alert_id,
            detail=req.approval_note or "Rejected",
        )
        return rejected

    async def _dispatch_approved(self, rec: CommunityAlertRecord, attempt_num: int) -> CommunityAlertRecord:
        if rec.state not in ("APPROVED", "DISPATCHED"):
            raise HTTPException(status_code=409, detail="Only human-approved community alerts can be dispatched.")

        payload = rec.model_dump()
        ws_count = await self.hub.community.broadcast_event("COMMUNITY_ALERT", payload)
        if ws_count > 0:
            record_delivery(rec.alert_id, rec.incident_id, "COMMUNITY", "WEBSOCKET", f"{ws_count}_community_clients", "SENT", attempt_num)

        matched_device_ids = {m.device_id for m in rec.matched_subscriptions if m.device_id}
        fcm_sent = 0
        fcm_failed = 0
        if matched_device_ids:
            tokens = get_raw_fcm_tokens_for_audience("COMMUNITY", device_ids=matched_device_ids)
            for dev in tokens:
                lang = dev.get("language_pref", "both")
                title = rec.title_ta if lang == "ta" else rec.title_en
                body = f"{rec.message_en}\n{rec.message_ta}" if lang == "both" else (rec.message_ta if lang == "ta" else rec.message_en)
                res = fcm_client.send_to_token(
                    fcm_token=dev["fcm_token"],
                    title=title,
                    body=body,
                    data={
                        "channel": "COMMUNITY",
                        "alert_id": rec.alert_id,
                        "incident_id": rec.incident_id,
                        "severity": rec.severity,
                        "location_name": rec.location_name,
                        "latitude": str(rec.latitude),
                        "longitude": str(rec.longitude),
                        "simulation_mode": str(rec.simulation_mode).lower(),
                        "approved_by": str(rec.approved_by or ""),
                        "title_en": rec.title_en,
                        "title_ta": rec.title_ta,
                        "message_en": rec.message_en,
                        "message_ta": rec.message_ta,
                    },
                    android_channel_id="fireline_community_advisories",
                    high_priority=rec.severity in ("CRITICAL", "HIGH"),
                )
                record_delivery(rec.alert_id, rec.incident_id, "COMMUNITY", "FCM", dev["device_id"], res.status, attempt_num, res.detail)
                if res.sent:
                    fcm_sent += 1
                elif res.retryable:
                    fcm_failed += 1

        if ws_count > 0 or fcm_sent > 0:
            new_state = "DISPATCHED"
            dlv_status = "DELIVERED"
        elif attempt_num > 1 or fcm_failed > 0:
            new_state = "APPROVED"
            dlv_status = "FAILED_RETRY_QUEUED"
        else:
            # Record approved even when no client/FCM is currently connected so store-and-forward delivers on reconnect
            new_state = "APPROVED"
            dlv_status = "PENDING"

        updated = update_community_delivery(
            rec.alert_id,
            new_state=new_state,
            delivery_status=dlv_status,  # type: ignore[arg-type]
            ws_count=ws_count,
            fcm_sent=fcm_sent,
            fcm_failed=fcm_failed,
        )
        return updated or rec


class RetryQueueService:
    def __init__(self, ops_svc: OperationsNotificationService, comm_svc: CommunityNotificationService) -> None:
        self.ops_svc = ops_svc
        self.comm_svc = comm_svc

    async def process_retries(self) -> dict[str, int]:
        init_db()
        ops_pending = list_pending_ops_alerts()
        comm_pending = list_pending_community_alerts()

        ops_delivered = 0
        ops_requeued = 0
        for item in ops_pending:
            res = await self.ops_svc._attempt_delivery(item, attempt_num=item.delivery_attempts + 1)
            if res.delivery_status == "DELIVERED":
                ops_delivered += 1
            else:
                ops_requeued += 1

        comm_delivered = 0
        comm_requeued = 0
        for item in comm_pending:
            res = await self.comm_svc._dispatch_approved(item, attempt_num=item.delivery_attempts + 1)
            if res.delivery_status == "DELIVERED":
                comm_delivered += 1
            else:
                comm_requeued += 1

        return {
            "operations_checked": len(ops_pending),
            "operations_delivered": ops_delivered,
            "operations_requeued": ops_requeued,
            "community_checked": len(comm_pending),
            "community_delivered": comm_delivered,
            "community_requeued": comm_requeued,
            "fcm_configured": int(is_fcm_configured()),
        }


def register_device(req: DeviceRegistrationRequest) -> DeviceRecord:
    init_db()
    if req.audience == "COMMUNITY" and not req.consent_granted:
        raise HTTPException(
            status_code=400,
            detail="Community device registration requires explicit user consent (consent_granted=true).",
        )
    rec = upsert_device_token(
        device_id=req.device_id,
        fcm_token=req.fcm_token,
        platform=req.platform,
        audience=req.audience,
        role_or_locality=req.role_or_locality,
        language_pref=req.language_pref,
        consent_granted=req.consent_granted,
    )
    append_audit_log(
        actor=req.device_id,
        actor_role=req.audience,
        action="DEVICE_REGISTERED",
        target_id=req.device_id,
        detail=f"platform={req.platform} audience={req.audience} role_or_locality={req.role_or_locality} has_fcm={rec.has_fcm_token}",
    )
    return rec


def unified_history(channel: str = "ALL", severity: str | None = None, limit: int = 200) -> dict[str, Any]:
    init_db()
    ch = channel.upper()
    ops = list_ops_alerts(severity=severity, limit=limit) if ch in ("ALL", "OPERATIONS") else []
    comm = list_community_alerts(limit=limit) if ch in ("ALL", "COMMUNITY") else []
    if severity and comm:
        comm = [c for c in comm if c.severity == severity.upper()]
    legacy = list_alerts(severity=severity, limit=limit) if ch in ("ALL", "LEGACY") else []
    return {
        "channel_filter": ch,
        "operations_alerts": [o.model_dump() for o in ops],
        "community_alerts": [c.model_dump() for c in comm],
        "legacy_alerts": [a.model_dump() for a in legacy],
    }
