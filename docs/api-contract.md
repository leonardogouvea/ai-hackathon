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

Streams classified CSI events plus their Gemma reasoning result as they happen. Implemented as
Server-Sent Events (SSE) for hackathon simplicity — one open GET connection, one `event:` per
classified frame window. (See open question below on SSE vs WebSocket.)

Each message:

```json
{
  "event_id": "b3f1c2b0-...-0001",
  "session_id": "b3f1c2b0-...-9e21",
  "timestamp": "2026-07-08T14:30:12Z",
  "activity_class": "fall",
  "confidence": 0.94,
  "immobility_duration_seconds": 12,
  "reasoning": {
    "decision": "ALERT",
    "confidence": 0.88,
    "justification": "High-confidence fall at 2am with no movement for 12s and a low-mobility profile.",
    "summary": "Possible fall detected for Maria at 14:30 UTC. No movement for 12s since impact. Immediate check recommended."
  },
  "guardrail_triggered": false
}
```

| Field | Type | Notes |
|---|---|---|
| `activity_class` | `"fall" \| "lying" \| "idle" \| "transition" \| "walking"` | output of the CNN-LSTM model |
| `confidence` | number 0–1 | model confidence for `activity_class` |
| `immobility_duration_seconds` | number \| `null` | how long the person has been still; `null` if not applicable (e.g. `walking`) |
| `reasoning` | object \| `null` | `null` while the Gemma call is still pending; see [Gemma reasoning contract](#gemma-reasoning-json-contract) below |
| `reasoning.summary` | string \| `null` | only populated when `decision = "ALERT"` |
| `guardrail_triggered` | boolean | `true` if the safety guardrail forced the decision instead of (or because of a failure of) Gemma — see [Safety guardrail](#safety-guardrail) |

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

## Open questions (resolve with #4 / #6 owners before implementation)

- **SSE vs WebSocket for `/events`**: this draft assumes SSE (simpler, one-directional, fine
  for a demo). Confirm the dashboard doesn't need to send anything back over the same
  connection.
- **Polling vs push for `/status`**: this draft assumes the dashboard polls `/status`
  periodically. If the status card should update as fast as `/events`, we may drop `/status`
  and derive it client-side from the event stream instead.
- **Guardrail thresholds**: confirm default confidence/immobility threshold values once the
  model's evaluation charts (#21) are available, and confirm they're read from env config.
- **Multi-session support**: this draft assumes a single active stream session (fine for a
  single-elderly demo). Confirm this is sufficient for the submission.
