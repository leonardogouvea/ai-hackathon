from datetime import datetime

from fastapi import APIRouter, Query

from app.models.schemas import Alert
from app.services.alert_engine import alert_engine

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=dict)
async def get_alerts(limit: int = 50, since: datetime | None = Query(default=None)):
    return {"alerts": alert_engine.get_alerts(limit=limit, since=since)}
