from datetime import UTC, datetime
from unittest.mock import patch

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
    return ElderlyProfile(name="Maria", age=82, mobility_level="low", known_conditions=["hypertension"])


def _alert_reasoning() -> ReasoningDecision:
    return ReasoningDecision(
        decision="ALERT",
        confidence=0.88,
        justification="High-confidence fall at 2am.",
        summary="Possible fall for Maria at 02:30 UTC. Immediate check.",
    )


def _observe_reasoning() -> ReasoningDecision:
    return ReasoningDecision(
        decision="OBSERVE",
        confidence=0.55,
        justification="Ambiguous event.",
        summary=None,
    )


def _ignore_reasoning() -> ReasoningDecision:
    return ReasoningDecision(
        decision="IGNORE",
        confidence=0.90,
        justification="Normal activity.",
        summary=None,
    )


# --- Guardrail fires ---

def test_guardrail_fires_when_llm_fails():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=None, elderly_profile=_profile())

    assert alert is not None
    assert alert.decision_source == "guardrail"
    # no caregiver_phone on profile → Twilio not called → False
    assert alert.caregiver_notified is False


def test_caregiver_notified_true_when_twilio_sends():
    engine = AlertEngine()
    profile = ElderlyProfile(
        name="Maria", age=82, mobility_level="low",
        caregiver_phone="+5511999999999", country_code="BR",
    )
    with patch("app.services.alert_engine.twilio_notifier.notify", return_value=True):
        alert = engine.process(_event(), reasoning=None, elderly_profile=profile)

    assert alert is not None
    assert alert.caregiver_notified is True


def test_guardrail_fires_when_llm_returns_observe():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=_observe_reasoning(), elderly_profile=_profile())

    assert alert is not None
    assert alert.decision_source == "guardrail"


def test_guardrail_fires_when_llm_returns_ignore():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=_ignore_reasoning(), elderly_profile=_profile())

    assert alert is not None
    assert alert.decision_source == "guardrail"


def test_guardrail_uses_llm_summary_when_available():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=_alert_reasoning(), elderly_profile=_profile())

    # guardrail fires (high conf + immobility), should use LLM summary
    assert alert.decision_source == "guardrail"
    assert "Maria" in alert.summary


def test_guardrail_generates_template_summary_when_llm_fails():
    engine = AlertEngine()
    alert = engine.process(_event(), reasoning=None, elderly_profile=_profile())

    assert "Maria" in alert.summary
    assert "35s" in alert.summary


# --- Guardrail does NOT fire ---

def test_guardrail_does_not_fire_on_low_confidence():
    engine = AlertEngine()
    alert = engine.process(
        _event(confidence=0.70),   # below 0.85 threshold
        reasoning=None,
        elderly_profile=_profile(),
    )
    assert alert is None


def test_guardrail_does_not_fire_without_immobility():
    engine = AlertEngine()
    alert = engine.process(
        _event(immobility_duration_seconds=None),
        reasoning=None,
        elderly_profile=_profile(),
    )
    assert alert is None


def test_guardrail_does_not_fire_on_non_fall_activity():
    engine = AlertEngine()
    alert = engine.process(
        _event(activity_class="lying", confidence=0.95, immobility_duration_seconds=60.0),
        reasoning=None,
        elderly_profile=_profile(),
    )
    assert alert is None


def test_guardrail_does_not_fire_on_short_immobility():
    engine = AlertEngine()
    alert = engine.process(
        _event(immobility_duration_seconds=10.0),   # below 30s threshold
        reasoning=None,
        elderly_profile=_profile(),
    )
    assert alert is None


# --- LLM ALERT without guardrail ---

def test_llm_alert_without_guardrail_triggers_alert():
    engine = AlertEngine()
    # low confidence fall → guardrail doesn't fire; but LLM says ALERT
    alert = engine.process(
        _event(confidence=0.70, immobility_duration_seconds=5.0),
        reasoning=_alert_reasoning(),
        elderly_profile=_profile(),
    )
    assert alert is not None
    assert alert.decision_source == "llm"
    assert alert.justification == "High-confidence fall at 2am."


def test_llm_observe_returns_none():
    engine = AlertEngine()
    alert = engine.process(
        _event(confidence=0.55, immobility_duration_seconds=5.0),
        reasoning=_observe_reasoning(),
        elderly_profile=_profile(),
    )
    assert alert is None


def test_llm_ignore_returns_none():
    engine = AlertEngine()
    alert = engine.process(
        _event(activity_class="walking", confidence=0.92, immobility_duration_seconds=None),
        reasoning=_ignore_reasoning(),
        elderly_profile=_profile(),
    )
    assert alert is None


# --- Storage and retrieval ---

def test_alerts_stored_and_retrievable():
    engine = AlertEngine()
    engine.process(_event(), reasoning=None, elderly_profile=_profile())
    engine.process(_event(event_id="evt-002"), reasoning=None, elderly_profile=_profile())

    alerts = engine.get_alerts()
    assert len(alerts) == 2


def test_get_alerts_limit():
    engine = AlertEngine()
    for i in range(5):
        engine.process(_event(event_id=f"evt-{i}"), reasoning=None, elderly_profile=_profile())

    assert len(engine.get_alerts(limit=3)) == 3


def test_get_alerts_since_filter():
    from datetime import timedelta
    engine = AlertEngine()
    engine.process(_event(), reasoning=None, elderly_profile=_profile())

    future = datetime.now(UTC) + timedelta(hours=1)
    assert engine.get_alerts(since=future) == []


# --- Caregiver notification ---

def test_caregiver_notified_logs_warning():
    engine = AlertEngine()
    with patch("app.services.alert_engine.logger") as mock_log:
        engine.process(_event(), reasoning=None, elderly_profile=_profile())
        mock_log.warning.assert_called_once()
        call_args = mock_log.warning.call_args[0]
        assert "Maria" in call_args[1]


# --- Guardrail threshold override via env ---

def test_guardrail_threshold_configurable(monkeypatch):
    monkeypatch.setenv("GUARDRAIL_FALL_CONFIDENCE", "0.99")
    import importlib

    import app.services.alert_engine as mod
    importlib.reload(mod)
    engine = mod.AlertEngine()

    # confidence=0.94 is below the new threshold of 0.99 → guardrail shouldn't fire
    alert = engine.process(_event(confidence=0.94), reasoning=None, elderly_profile=_profile())
    assert alert is None

    importlib.reload(mod)  # restore defaults
