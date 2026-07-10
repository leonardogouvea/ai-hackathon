from datetime import datetime

from fastapi import APIRouter, Query

from app.models.schemas import Alert, AlertSeverity, AlertType, WarningCreateRequest
from app.services.alert_engine import alert_engine
from app.services.profile_store import profile_store

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=dict)
async def get_alerts(
    limit: int = 50,
    since: datetime | None = Query(default=None),
    severity: AlertSeverity | None = Query(default=None),
    alert_type: AlertType | None = Query(default=None),
    elderly_id: str | None = Query(default=None),
):
    alerts = alert_engine.get_alerts(
        limit=limit,
        since=since,
        severity=severity,
        alert_type=alert_type,
        elderly_id=elderly_id,
    )
    return {"alerts": alerts}


@router.get("/history", response_model=dict)
async def get_alert_history(
    limit: int = 100,
    since: datetime | None = Query(default=None),
    severity: AlertSeverity | None = Query(default=None),
    alert_type: AlertType | None = Query(default=None),
    elderly_id: str | None = Query(default=None),
):
    """Full alert history with optional filters. Alias for GET /alerts with higher default limit."""
    alerts = alert_engine.get_alerts(
        limit=limit,
        since=since,
        severity=severity,
        alert_type=alert_type,
        elderly_id=elderly_id,
    )
    return {
        "total": len(alerts),
        "alerts": alerts,
    }


@router.post("/warning", response_model=Alert, status_code=201)
async def create_warning(req: WarningCreateRequest):
    """Manually trigger a non-critical warning (extended immobility, bed time, no movement).

    The dashboard monitoring logic calls this when it detects prolonged inactivity
    or extended lying that hasn't crossed the fall guardrail threshold.
    """
    elderly_profile = None
    if req.elderly_id:
        elderly_profile = profile_store.to_context_profile(req.elderly_id)

    return alert_engine.create_warning(
        session_id=req.session_id,
        activity_class=req.activity_class,
        alert_type=req.alert_type,
        justification=req.justification,
        elderly_profile=elderly_profile,
        elderly_id=req.elderly_id,
        immobility_duration_seconds=req.immobility_duration_seconds,
    )
