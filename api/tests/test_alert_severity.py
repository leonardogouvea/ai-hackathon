"""Tests for alert severity levels and warning alert creation."""
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: F401 — triggers app registration
from app.models.schemas import CSIEvent, ElderlyProfile, ReasoningDecision
from app.services.alert_engine import AlertEngine


def _event(**kwargs) -> CSIEvent:
    defaults = dict(
        event_id="evt-001",
        session_id="ses-001",
        timestamp=datetime(2026, 7, 9, 2, 30, tzinfo=UTC),
        activity_class="fall",
        confidence=0.94,
        immobility_duration_seconds=35.0,
    )
    return CSIEvent(**{**defaults, **kwargs})


def _profile() -> ElderlyProfile:
    return ElderlyProfile(
        name="Maria", age=82, mobility_level="low",
        known_conditions=["hypertension"],
        disabilities=["vision impairment"],
    )


# ---------------------------------------------------------------------------
# Critical alert severity
# ---------------------------------------------------------------------------


def test_fall_alert_is_critical():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=None, elderly_profile=_profile())
    assert alert is not None
    assert alert.severity == "critical"
    assert alert.alert_type == "fall_detected"


def test_llm_alert_is_critical():
    engine = AlertEngine()
    reasoning = ReasoningDecision(
        decision="ALERT",
        confidence=0.88,
        justification="High-confidence fall.",
        summary="Possible fall for Maria.",
    )
    alert = engine.process(
        _event(confidence=0.70, immobility_duration_seconds=5.0),
        reasoning=reasoning,
        elderly_profile=_profile(),
    )
    assert alert is not None
    assert alert.severity == "critical"
    assert alert.decision_source == "llm"


# ---------------------------------------------------------------------------
# Warning alerts
# ---------------------------------------------------------------------------


def test_create_warning_extended_immobility():
    engine = AlertEngine()
    alert = engine.create_warning(
        session_id="ses-001",
        activity_class="lying",
        alert_type="extended_immobility",
        justification="No movement for 20 minutes.",
        elderly_profile=_profile(),
    )
    assert alert.severity == "warning"
    assert alert.alert_type == "extended_immobility"
    assert alert.decision_source == "manual"
    assert "Maria" in alert.summary


def test_create_warning_extended_bed_time():
    engine = AlertEngine()
    alert = engine.create_warning(
        session_id="ses-001",
        activity_class="lying",
        alert_type="extended_bed_time",
        justification="In bed for over 4 hours.",
    )
    assert alert.severity == "warning"
    assert alert.alert_type == "extended_bed_time"


def test_create_warning_no_movement():
    engine = AlertEngine()
    alert = engine.create_warning(
        session_id="ses-001",
        activity_class="idle",
        alert_type="no_movement",
        justification="No movement detected in monitoring window.",
    )
    assert alert.severity == "warning"


def test_warnings_appear_in_get_alerts():
    engine = AlertEngine()
    engine.create_warning(
        session_id="ses-001",
        activity_class="lying",
        alert_type="extended_bed_time",
        justification="Test.",
    )
    engine.process(_event(), reasoning=None, elderly_profile=_profile())

    all_alerts = engine.get_alerts()
    assert len(all_alerts) == 2

    warnings = engine.get_alerts(severity="warning")
    assert len(warnings) == 1
    assert warnings[0].alert_type == "extended_bed_time"

    criticals = engine.get_alerts(severity="critical")
    assert len(criticals) == 1
    assert criticals[0].severity == "critical"


def test_filter_by_alert_type():
    engine = AlertEngine()
    engine.create_warning(session_id="s", activity_class="lying", alert_type="extended_immobility", justification=".")
    engine.create_warning(session_id="s", activity_class="idle", alert_type="no_movement", justification=".")

    result = engine.get_alerts(alert_type="extended_immobility")
    assert len(result) == 1
    assert result[0].alert_type == "extended_immobility"


def test_filter_by_elderly_id():
    engine = AlertEngine()
    engine.create_warning(session_id="s", activity_class="lying", alert_type="no_movement",
                          justification=".", elderly_id="elderly-123")
    engine.create_warning(session_id="s", activity_class="lying", alert_type="no_movement",
                          justification=".", elderly_id="elderly-456")

    result = engine.get_alerts(elderly_id="elderly-123")
    assert len(result) == 1
    assert result[0].elderly_id == "elderly-123"


# ---------------------------------------------------------------------------
# HTTP endpoints for warning alerts
# ---------------------------------------------------------------------------


@pytest.fixture
def client():
    return TestClient(app)


def test_http_post_warning(client):
    resp = client.post("/alerts/warning", json={
        "session_id": "ses-http-001",
        "alert_type": "extended_bed_time",
        "activity_class": "lying",
        "immobility_duration_seconds": 14400.0,
        "justification": "Patient has been lying down for 4+ hours.",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["severity"] == "warning"
    assert data["alert_type"] == "extended_bed_time"
    assert data["decision_source"] == "manual"


def test_http_get_alerts_severity_filter(client):
    client.post("/alerts/warning", json={
        "session_id": "ses-filter-001",
        "alert_type": "no_movement",
        "activity_class": "idle",
        "justification": "No movement.",
    })
    resp = client.get("/alerts?severity=warning")
    assert resp.status_code == 200
    alerts = resp.json()["alerts"]
    assert all(a["severity"] == "warning" for a in alerts)


def test_http_get_alert_history(client):
    resp = client.get("/alerts/history")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "alerts" in data
