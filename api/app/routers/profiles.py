from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import (
    CaregiverCreateRequest,
    CaregiverProfile,
    ElderlyPersonCreateRequest,
    ElderlyPersonProfile,
    ElderlyPersonUpdateRequest,
)
from app.services.profile_store import profile_store

router = APIRouter(prefix="/profiles", tags=["profiles"])


# ---------------------------------------------------------------------------
# Caregiver endpoints
# ---------------------------------------------------------------------------


@router.post("/caregiver", response_model=CaregiverProfile, status_code=201)
async def create_caregiver(req: CaregiverCreateRequest):
    return profile_store.create_caregiver(req)


@router.get("/caregiver/{caregiver_id}", response_model=CaregiverProfile)
async def get_caregiver(caregiver_id: str):
    profile = profile_store.get_caregiver(caregiver_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Caregiver not found")
    return profile


@router.get("/caregiver", response_model=list[CaregiverProfile])
async def list_caregivers():
    return profile_store.list_caregivers()


# ---------------------------------------------------------------------------
# Elderly person endpoints
# ---------------------------------------------------------------------------


@router.post("/elderly", response_model=ElderlyPersonProfile, status_code=201)
async def create_elderly(req: ElderlyPersonCreateRequest):
    if req.caregiver_id and not profile_store.get_caregiver(req.caregiver_id):
        raise HTTPException(status_code=404, detail="Caregiver not found")
    return profile_store.create_elderly(req)


@router.get("/elderly", response_model=list[ElderlyPersonProfile])
async def list_elderly(caregiver_id: str | None = Query(default=None)):
    return profile_store.list_elderly(caregiver_id=caregiver_id)


@router.get("/elderly/{elderly_id}", response_model=ElderlyPersonProfile)
async def get_elderly(elderly_id: str):
    profile = profile_store.get_elderly(elderly_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Elderly profile not found")
    return profile


@router.put("/elderly/{elderly_id}", response_model=ElderlyPersonProfile)
async def update_elderly(elderly_id: str, req: ElderlyPersonUpdateRequest):
    updated = profile_store.update_elderly(elderly_id, req)
    if not updated:
        raise HTTPException(status_code=404, detail="Elderly profile not found")
    return updated
