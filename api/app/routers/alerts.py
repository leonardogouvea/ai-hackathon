from fastapi import APIRouter
from typing import List
from app.models.schemas import Alert

router = APIRouter(prefix="/alerts", tags=["alerts"])

_alerts: List[Alert] = []


@router.get("", response_model=List[Alert])
async def get_alerts():
    # TODO: backed by alert engine (issue #28)
    return _alerts


@router.get("/status")
async def get_status():
    return {
        "total_alerts": len(_alerts),
        "last_alert": _alerts[-1].timestamp if _alerts else None,
    }
