"""In-memory profile store for caregivers and elderly persons.

No database for the hackathon — data lives in process memory and resets on restart.
The interface is designed so a DB-backed implementation can be swapped in later.
"""
import uuid
from datetime import datetime, timezone

from app.models.schemas import (
    CaregiverCreateRequest,
    CaregiverProfile,
    ElderlyPersonCreateRequest,
    ElderlyPersonProfile,
    ElderlyPersonUpdateRequest,
    ElderlyProfile,
)


class ProfileStore:
    def __init__(self) -> None:
        self._caregivers: dict[str, CaregiverProfile] = {}
        self._elderly: dict[str, ElderlyPersonProfile] = {}

    # ------------------------------------------------------------------
    # Caregiver CRUD
    # ------------------------------------------------------------------

    def create_caregiver(self, req: CaregiverCreateRequest) -> CaregiverProfile:
        now = datetime.now(timezone.utc)
        profile = CaregiverProfile(
            caregiver_id=str(uuid.uuid4()),
            name=req.name,
            email=req.email,
            phone=req.phone,
            country_code=req.country_code,
            created_at=now,
        )
        self._caregivers[profile.caregiver_id] = profile
        return profile

    def get_caregiver(self, caregiver_id: str) -> CaregiverProfile | None:
        return self._caregivers.get(caregiver_id)

    def list_caregivers(self) -> list[CaregiverProfile]:
        return list(self._caregivers.values())

    # ------------------------------------------------------------------
    # Elderly person CRUD
    # ------------------------------------------------------------------

    def create_elderly(self, req: ElderlyPersonCreateRequest) -> ElderlyPersonProfile:
        now = datetime.now(timezone.utc)
        profile = ElderlyPersonProfile(
            elderly_id=str(uuid.uuid4()),
            caregiver_id=req.caregiver_id,
            name=req.name,
            age=req.age,
            mobility_level=req.mobility_level,
            known_conditions=req.known_conditions,
            disabilities=req.disabilities,
            notes=req.notes,
            caregiver_phone=req.caregiver_phone,
            country_code=req.country_code,
            created_at=now,
            updated_at=now,
        )
        self._elderly[profile.elderly_id] = profile
        return profile

    def get_elderly(self, elderly_id: str) -> ElderlyPersonProfile | None:
        return self._elderly.get(elderly_id)

    def list_elderly(self, caregiver_id: str | None = None) -> list[ElderlyPersonProfile]:
        persons = list(self._elderly.values())
        if caregiver_id:
            persons = [p for p in persons if p.caregiver_id == caregiver_id]
        return persons

    def update_elderly(
        self, elderly_id: str, req: ElderlyPersonUpdateRequest
    ) -> ElderlyPersonProfile | None:
        profile = self._elderly.get(elderly_id)
        if not profile:
            return None
        updated = profile.model_copy(
            update={k: v for k, v in req.model_dump().items() if v is not None},
        )
        updated = updated.model_copy(update={"updated_at": datetime.now(timezone.utc)})
        self._elderly[elderly_id] = updated
        return updated

    def to_context_profile(self, elderly_id: str) -> ElderlyProfile | None:
        """Convert a stored profile to the lightweight context model used by Gemma."""
        p = self._elderly.get(elderly_id)
        if not p:
            return None
        return ElderlyProfile(
            name=p.name,
            age=p.age,
            mobility_level=p.mobility_level,
            known_conditions=p.known_conditions,
            disabilities=p.disabilities,
            caregiver_phone=p.caregiver_phone,
            country_code=p.country_code,
        )


profile_store = ProfileStore()
