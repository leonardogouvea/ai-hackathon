# /api

FastAPI backend: inference service, Gemma/Fireworks reasoning client, and alert engine.

- `POST /stream/start` — start consuming a CSI stream (replay or live)
- `GET /events` — stream classified events (SSE/WebSocket)
- `GET /status` — current elderly status
- `GET /alerts` — alert history

Contract details live in [`/docs/api-contract.md`](../docs/api-contract.md).

**Safety guardrail:** a high-confidence fall + long immobility always triggers an alert engine
response, independent of the Gemma/Fireworks call succeeding.

See [#24](https://github.com/leonardogouvea/ai-hackathon/issues/24)–[#30](https://github.com/leonardogouvea/ai-hackathon/issues/30) for the task breakdown.
