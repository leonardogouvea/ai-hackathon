from datetime import datetime

from fastapi import APIRouter, Query

from app.models.schemas import Alert

router = APIRouter(prefix="/alerts", tags=["alerts"])

_alerts: list[Alert] = []


@router.get("")
async def get_alerts(limit: int = 50, since: datetime | None = Query(default=None)):
    # TODO: backed by alert engine (issue #28)
    alerts = _alerts
    if since is not None:
        alerts = [a for a in alerts if a.triggered_at >= since]
    return {"alerts": list(reversed(alerts))[:limit]}
