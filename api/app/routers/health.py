from datetime import UTC, datetime

from fastapi import APIRouter

from app.models.schemas import HealthResponse
from app.services.detection import detection_service

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        version="0.1.0",
        timestamp=datetime.now(UTC),
        model_loaded=detection_service.model_loaded,
    )
