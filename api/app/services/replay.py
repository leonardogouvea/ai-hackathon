"""Replay engine — streams a pre-recorded scenario through the full inference pipeline (#25/#29).

Flow:
  1. Load scenario .npy window (250, 90)
  2. Stream raw CSI chunks → csi_data SSE events (visual feed for dashboard chart)
  3. Run FallDetector inference → prediction SSE event
  4. Call Gemma reasoning → reasoning SSE event
  5. Run alert engine → alert SSE event (if warranted)
  6. For fall scenarios: emit immobility updates at 5s/15s/30s intervals (guardrail fires at 30s)
  7. Emit done event and stop session
"""
import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from app.models.schemas import CSIEvent
from app.services.alert_engine import alert_engine
from app.services.detection import detection_service
from app.services.reasoning import ReasoningService
from app.services.session import session_state

logger = logging.getLogger(__name__)

_SCENARIOS_DIR = Path(os.getenv("SCENARIOS_DIR") or str(Path(__file__).resolve().parents[3] / "data" / "scenarios"))
_CHUNK_TIMESTEPS = 25          # 250 total / 10 chunks
_SIMULATED_HZ = 100
_CHUNK_DURATION_S = _CHUNK_TIMESTEPS / _SIMULATED_HZ  # 0.25s per chunk at 100Hz

_reasoning_service = ReasoningService()


async def run_replay(scenario: str, speed: float) -> None:
    """Background task: replay a scenario through the full pipeline."""
    window: np.ndarray = np.load(_SCENARIOS_DIR / f"{scenario}.npy")  # (250, 90)

    # Stream raw CSI chunks for the dashboard signal chart
    n_timesteps = window.shape[0]
    for start in range(0, n_timesteps, _CHUNK_TIMESTEPS):
        chunk = window[start : start + _CHUNK_TIMESTEPS]
        await session_state.push_event({
            "type": "csi_data",
            "timestep_start": start,
            "data": chunk.tolist(),
        })
        await asyncio.sleep(_CHUNK_DURATION_S / speed)

    # Run inference on the full window
    activity_class, confidence = detection_service.predict(window)
    now = datetime.now(timezone.utc)

    event = CSIEvent(
        event_id=str(uuid.uuid4()),
        session_id=session_state.session_id,
        timestamp=now,
        activity_class=activity_class,
        confidence=confidence,
        immobility_duration_seconds=None,
    )
    session_state.current_activity = activity_class
    session_state.last_event_at = now

    await session_state.push_event({"type": "prediction", "event": event.model_dump(mode="json")})
    logger.info("[replay] prediction: %s conf=%.4f", activity_class, confidence)

    # LLM reasoning
    reasoning = await _reasoning_service.reason(event, _build_context(event))
    if reasoning:
        session_state.last_decision = reasoning.decision
        await session_state.push_event({"type": "reasoning", "decision": reasoning.model_dump(mode="json")})
        logger.info("[replay] reasoning: %s", reasoning.decision)

    # Alert engine (may fire via LLM decision or guardrail)
    alert = alert_engine.process(event, reasoning, session_state.elderly_profile)
    if alert:
        await session_state.push_event({"type": "alert", "alert": alert.model_dump(mode="json")})
        logger.info("[replay] alert fired: source=%s", alert.decision_source)

    # Immobility simulation for fall scenarios (shows guardrail activating at 30s)
    if activity_class == "fall":
        alerted = alert is not None
        for immobility_s in (5.0, 15.0, 30.0):
            await asyncio.sleep(2.0 / speed)  # 2s real-time between updates

            immob_event = CSIEvent(
                event_id=str(uuid.uuid4()),
                session_id=session_state.session_id,
                timestamp=datetime.now(timezone.utc),
                activity_class="fall",
                confidence=confidence,
                immobility_duration_seconds=immobility_s,
            )
            session_state.immobility_duration_seconds = immobility_s
            await session_state.push_event({
                "type": "prediction",
                "event": immob_event.model_dump(mode="json"),
            })

            if not alerted:
                immob_alert = alert_engine.process(immob_event, None, session_state.elderly_profile)
                if immob_alert:
                    await session_state.push_event({
                        "type": "alert",
                        "alert": immob_alert.model_dump(mode="json"),
                    })
                    alerted = True
                    logger.info("[replay] guardrail alert at %.0fs immobility", immobility_s)

    await asyncio.sleep(1.0)
    await session_state.push_event({"type": "done"})
    session_state.stop()
    logger.info("[replay] scenario '%s' complete", scenario)


def _build_context(event: CSIEvent) -> dict:
    profile = session_state.elderly_profile
    return {
        "time_of_day_utc": event.timestamp.strftime("%H:%M"),
        "elderly_profile": profile.model_dump() if profile else {},
        "recent_activity": session_state.current_activity,
        "immobility_duration_seconds": event.immobility_duration_seconds,
    }
