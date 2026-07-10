"""Tests for profile management endpoints and store."""
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.schemas import CaregiverCreateRequest, ElderlyPersonCreateRequest
from app.services.profile_store import ProfileStore


# ---------------------------------------------------------------------------
# ProfileStore unit tests
# ---------------------------------------------------------------------------


def test_create_and_get_caregiver():
    store = ProfileStore()
    req = CaregiverCreateRequest(name="Ana", email="ana@example.com", phone="+5511999990000")
    c = store.create_caregiver(req)

    assert c.caregiver_id
    assert c.name == "Ana"
    assert store.get_caregiver(c.caregiver_id) == c


def test_get_caregiver_not_found():
    store = ProfileStore()
    assert store.get_caregiver("nonexistent") is None


def test_create_and_get_elderly():
    store = ProfileStore()
    req = ElderlyPersonCreateRequest(
        name="Maria",
        age=82,
        mobility_level="low",
        known_conditions=["hypertension"],
        disabilities=["vision impairment"],
        caregiver_phone="+5511999990000",
        country_code="BR",
    )
    p = store.create_elderly(req)

    assert p.elderly_id
    assert p.name == "Maria"
    assert "hypertension" in p.known_conditions
    assert "vision impairment" in p.disabilities
    assert isinstance(p.created_at, datetime)
    assert p.created_at.tzinfo is UTC
    assert store.get_elderly(p.elderly_id) == p


def test_update_elderly():
    store = ProfileStore()
    req = ElderlyPersonCreateRequest(name="Carlos", age=75, mobility_level="medium")
    p = store.create_elderly(req)

    from app.models.schemas import ElderlyPersonUpdateRequest
    updated = store.update_elderly(p.elderly_id, ElderlyPersonUpdateRequest(age=76, notes="uses walker"))
    assert updated.age == 76
    assert updated.notes == "uses walker"
    assert updated.name == "Carlos"   # unchanged field preserved


def test_update_elderly_not_found():
    store = ProfileStore()
    from app.models.schemas import ElderlyPersonUpdateRequest
    result = store.update_elderly("nonexistent", ElderlyPersonUpdateRequest(age=80))
    assert result is None


def test_list_elderly_by_caregiver():
    store = ProfileStore()
    cg = store.create_caregiver(CaregiverCreateRequest(name="X", email="x@x.com", phone="+10000000000"))
    store.create_elderly(ElderlyPersonCreateRequest(name="A", age=70, mobility_level="high", caregiver_id=cg.caregiver_id))
    store.create_elderly(ElderlyPersonCreateRequest(name="B", age=80, mobility_level="low"))  # no caregiver

    result = store.list_elderly(caregiver_id=cg.caregiver_id)
    assert len(result) == 1
    assert result[0].name == "A"


def test_to_context_profile():
    store = ProfileStore()
    req = ElderlyPersonCreateRequest(
        name="Jose",
        age=88,
        mobility_level="low",
        known_conditions=["diabetes"],
        disabilities=["hearing loss"],
        caregiver_phone="+351912345678",
        country_code="PT",
    )
    p = store.create_elderly(req)
    ctx = store.to_context_profile(p.elderly_id)

    assert ctx is not None
    assert ctx.name == "Jose"
    assert ctx.country_code == "PT"
    assert "hearing loss" in ctx.disabilities


def test_to_context_profile_not_found():
    store = ProfileStore()
    assert store.to_context_profile("nonexistent") is None


# ---------------------------------------------------------------------------
# HTTP endpoint tests
# ---------------------------------------------------------------------------


@pytest.fixture
def client():
    return TestClient(app)


def test_http_create_caregiver(client):
    resp = client.post("/profiles/caregiver", json={
        "name": "Pedro", "email": "pedro@test.com", "phone": "+5511888880000", "country_code": "BR",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["caregiver_id"]
    assert data["name"] == "Pedro"


def test_http_get_caregiver_not_found(client):
    resp = client.get("/profiles/caregiver/nonexistent-id")
    assert resp.status_code == 404


def test_http_create_elderly_links_caregiver(client):
    cg = client.post("/profiles/caregiver", json={
        "name": "Luisa", "email": "luisa@test.com", "phone": "+5511777770000",
    }).json()

    resp = client.post("/profiles/elderly", json={
        "name": "Avó Maria",
        "age": 84,
        "mobility_level": "low",
        "known_conditions": ["heart disease"],
        "disabilities": [],
        "caregiver_id": cg["caregiver_id"],
        "caregiver_phone": "+5511777770000",
        "country_code": "BR",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["elderly_id"]
    assert data["caregiver_id"] == cg["caregiver_id"]


def test_http_create_elderly_invalid_caregiver(client):
    resp = client.post("/profiles/elderly", json={
        "name": "X", "age": 70, "mobility_level": "high", "caregiver_id": "nonexistent-id",
    })
    assert resp.status_code == 404


def test_http_update_elderly(client):
    p = client.post("/profiles/elderly", json={
        "name": "Tiago", "age": 70, "mobility_level": "medium",
    }).json()

    resp = client.put(f"/profiles/elderly/{p['elderly_id']}", json={"age": 71, "notes": "fell last month"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["age"] == 71
    assert data["notes"] == "fell last month"
    assert data["name"] == "Tiago"


def test_http_list_elderly(client):
    client.post("/profiles/elderly", json={"name": "ListTest1", "age": 65, "mobility_level": "high"})
    resp = client.get("/profiles/elderly")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
