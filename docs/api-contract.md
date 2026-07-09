# API Contract

Status: **draft v0** — needs sign-off from the Backend (#4, Leo) and Frontend (#6, João) owners
before implementation starts, per issue #14. Open questions are called out at the bottom.

This document is the source of truth for the shape of every request/response between the
FastAPI backend (`/api`), the Next.js dashboard (`/dashboard`), and the Gemma/Fireworks
reasoning layer. If backend and frontend disagree on a field, this file changes first, then
the code.

## Conventions

- Base URL (local dev): `http://localhost:8000`
- All request/response bodies are JSON, `Content-Type: application/json`.
- All timestamps are ISO 8601 UTC, e.g. `2026-07-08T14:32:05Z`.
- All errors use the same envelope:

```json
{
  "error": {
    "code": "invalid_scenario",
    "message": "Unknown replay scenario 'foo'"
  }
}
```

---

## POST /stream/start

Starts a CSI stream session that the inference service consumes — either a replay clip
(the two demo scenarios) or, later, a live source.

### Request

```json
{
  "mode": "replay",
  "scenario": "real_fall",
  "speed": 1.0,
  "elderly_profile": {
    "name": "Maria",
    "age": 82,
    "mobility_level": "low",
    "known_conditions": ["hypertension"]
  }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `mode` | `"replay" \| "live"` | yes | `"live"` is out of scope for the hackathon demo; reserved for the optional ESP32 path |
| `scenario` | `"real_fall" \| "false_positive"` | required if `mode = "replay"` | matches the two demo clips from #23 |
| `speed` | number | no, default `1.0` | replay playback speed multiplier |
| `elderly_profile` | object | yes | fed into the Gemma reasoning context on every event |

### Response — `200 OK`

```json
{
  "session_id": "b3f1c2b0-...-9e21",
  "status": "started",
  "mode": "replay",
  "scenario": "real_fall",
  "started_at": "2026-07-08T14:30:00Z"
}
```

### Errors

- `400 invalid_scenario` — unknown `mode`/`scenario` combination
- `409 session_already_running` — a stream session is already active (single-session demo, no concurrency needed)

---

## POST /stream/stop

Stops the active session, if any.

### Response — `200 OK`

```json
{ "stopped": true }
```

---

## GET /events

Server-Sent Events (SSE) stream. Keep one long-lived connection open; the server pushes typed
events as the replay progresses. No browser reconnect needed between demo runs — heartbeats keep
the connection alive while no session is active.

Each `data:` line is a JSON object with a `type` field:

### `csi_data` — raw signal chunk for the dashboard chart

```json
{ "type": "csi_data", "timestep_start": 0, "data": [[...25 rows × 90 cols...]] }
```

Emitted 10× per scenario (25-timestep chunks from the 250-step window at 100 Hz simulated rate).

### `prediction` — CNN-LSTM inference result

```json
{
  "type": "prediction",
  "event": {
    "event_id": "...",
    "session_id": "...",
    "timestamp": "2026-07-08T14:30:12Z",
    "activity_class": "fall",
    "confidence": 0.9998,
    "immobility_duration_seconds": null
  }
}
```

For fall scenarios, re-emitted at 5 s / 15 s / 30 s with increasing `immobility_duration_seconds`.

### `reasoning` — Gemma LLM decision

```json
{
  "type": "reasoning",
  "decision": {
    "decision": "ALERT",
    "confidence": 0.92,
    "justification": "High-confidence fall with prolonged immobility and low-mobility profile.",
    "summary": "Possible fall detected for Maria at 14:30 UTC..."
  }
}
```

Absent when `FIREWORKS_API_KEY` is unset (guardrail still fires independently).

### `alert` — caregiver notification triggered

```json
{
  "type": "alert",
  "alert": {
    "alert_id": "...",
    "session_id": "...",
    "triggered_at": "2026-07-08T14:30:42Z",
    "activity_class": "fall",
    "confidence": 0.9998,
    "decision_source": "guardrail",
    "summary": "Possible fall detected for Maria at 14:30 UTC. No movement for 30s since impact.",
    "justification": "Guardrail: high-confidence fall with prolonged immobility — alert triggered independently of LLM reasoning.",
    "caregiver_notified": true
  }
}
```

`decision_source` is `"guardrail"` or `"llm"`.

### `done` — scenario complete

```json
{ "type": "done" }
```

### `heartbeat` — keep-alive

```json
{ "type": "heartbeat" }
```

Emitted every 2 s while no session is active.

---

## GET /status

Current snapshot for the dashboard's elderly status card. Polled (see open question below on
polling vs pushing this over the same `/events` stream).

### Response — `200 OK`

```json
{
  "session_id": "b3f1c2b0-...-9e21",
  "current_activity": "idle",
  "last_event_at": "2026-07-08T14:31:00Z",
  "immobility_duration_seconds": 42,
  "last_decision": "OBSERVE",
  "stream_active": true
}
```

If no session has ever started, `session_id`, `last_event_at` and `last_decision` are `null`,
`current_activity` is `"unknown"`, and `stream_active` is `false`.

---

## GET /alerts

Alert history for the dashboard's LLM decision log.

### Query params

| Param | Type | Default | Notes |
|---|---|---|---|
| `limit` | number | 50 | max alerts returned, most recent first |
| `since` | ISO 8601 timestamp | none | only alerts triggered at/after this time |

### Response — `200 OK`

```json
{
  "alerts": [
    {
      "alert_id": "b3f1c2b0-...-a001",
      "session_id": "b3f1c2b0-...-9e21",
      "triggered_at": "2026-07-08T14:30:12Z",
      "activity_class": "fall",
      "confidence": 0.94,
      "decision_source": "llm",
      "summary": "Possible fall detected for Maria at 14:30 UTC. No movement for 12s since impact. Immediate check recommended.",
      "justification": "High-confidence fall at 2am with no movement for 12s and a low-mobility profile.",
      "caregiver_notified": true
    }
  ]
}
```

`decision_source` is `"llm"` when Gemma reached `ALERT` on its own, or `"guardrail"` when the
safety guardrail forced the alert (Gemma agreed, disagreed, failed, or timed out — doesn't
matter, the guardrail overrides).

---

## Gemma reasoning JSON contract

Every classified event (except pure `walking`/no-immobility events, at the backend's
discretion) is sent to Gemma via the Fireworks AI client with this input shape:

```json
{
  "event": {
    "activity_class": "fall",
    "confidence": 0.94,
    "immobility_duration_seconds": 12
  },
  "context": {
    "time_of_day": "14:30",
    "activity_history": ["walking", "transition", "fall"],
    "elderly_profile": {
      "name": "Maria",
      "age": 82,
      "mobility_level": "low",
      "known_conditions": ["hypertension"]
    }
  }
}
```

Gemma must respond with exactly this shape:

```json
{
  "decision": "ALERT",
  "confidence": 0.88,
  "justification": "High-confidence fall at 2am with no movement for 12s and a low-mobility profile.",
  "summary": "Possible fall detected for Maria at 14:30 UTC. No movement for 12s since impact. Immediate check recommended."
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `decision` | `"IGNORE" \| "OBSERVE" \| "ALERT"` | yes | any other value is treated as a parse failure |
| `confidence` | number 0–1 | yes | Gemma's own confidence in its decision (distinct from the CNN-LSTM's `activity_class` confidence) |
| `justification` | string | yes | short human-readable reasoning, shown in the LLM decision log panel |
| `summary` | string \| `null` | required when `decision = "ALERT"`, otherwise `null` | emergency summary handed to the alert engine for responders/caregiver |

A response that doesn't parse into this shape, or that times out, is treated as an LLM failure
— see below.

### Safety guardrail

This is the product's core safety thesis and it lives in the alert engine, not in Gemma:

> A high-confidence fall (`activity_class = "fall"` and `confidence` above threshold) combined
> with long immobility (`immobility_duration_seconds` above threshold) **always** results in
> `decision = "ALERT"` and `caregiver_notified = true`, regardless of what Gemma returns —
> including if the Fireworks API call errors or times out.

When the guardrail fires:
- `reasoning.decision` is forced to `"ALERT"`
- `reasoning.justification` is replaced with a fixed guardrail message (e.g. `"Guardrail: high-confidence fall with prolonged immobility, alerted independently of LLM reasoning."`)
- `reasoning.summary` is generated from a template if Gemma didn't return one (no LLM call needed to alert)
- `guardrail_triggered = true` on the event and `decision_source = "guardrail"` on the resulting alert

Thresholds (exact values TBD during model evaluation, #21) are configurable via environment
variables, not hardcoded.

---

---

## Replay mode — primary demo path (#29)

**The demo NEVER uses a live CSI source.** All presented footage comes from two pre-validated
clips extracted from the UT-HAR test set (`data/scenarios/`):

| Scenario | File | True label | Model conf | Expected outcome |
|---|---|---|---|---|
| `real_fall` | `real_fall.npy` | fall | 0.9998 | `ALERT` at 30s immobility (guardrail) |
| `false_positive` | `false_positive.npy` | sitdown | 0.4812 | `IGNORE` or `OBSERVE` — no alert |

### Replay timeline (speed=1.0)

```
0.0 s – 2.5 s   10× csi_data chunks (25 timesteps each @ 100 Hz simulated)
~2.5 s          1× prediction event (CNN-LSTM inference on full 250-step window)
~4-6 s          1× reasoning event (Gemma via Fireworks AI, may time out)
[fall only]
~6 s            prediction: immobility=5s
~8 s            prediction: immobility=15s
~10 s           prediction: immobility=30s → alert (guardrail fires)
~11 s           done event
```

At `speed=2.0` (recommended for demos), total wall-clock time is ~6 s + Gemma latency.

### Resolved open questions

- **SSE vs WebSocket**: resolved → SSE (#25). Dashboard only reads events, never writes back.
- **Polling vs push for `/status`**: dashboard may poll `/status` for the status card and
  read events from `/events` for the signal chart and LLM log.
- **Guardrail thresholds**: implemented defaults are `confidence ≥ 0.85` and `immobility ≥ 30s`,
  overridable via `GUARDRAIL_FALL_CONFIDENCE` and `GUARDRAIL_IMMOBILITY_SECONDS` env vars.
- **Multi-session support**: single-session confirmed — sufficient for the single-resident demo.
