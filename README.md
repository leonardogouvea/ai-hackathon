# WiFall Watch — Privacy-First Fall Detection via WiFi + LLM Reasoning

[![Hackathon](https://img.shields.io/badge/AMD%20Developer%20Hackathon-ACT%20II-red)](https://lablab.ai/ai-hackathons/amd-developer-hackathon-act-ii)
[![Status](https://img.shields.io/badge/status-in%20development-yellow)]()
[![License](https://img.shields.io/badge/license-MIT-blue)](./LICENSE)
<!-- TODO: add a build/CI badge once a workflow exists, and a "live demo" badge once #36 is deployed -->

**WiFall Watch** detects elderly falls using WiFi Channel State Information (CSI) — **zero
cameras, zero wearables** — with an LLM reasoning layer on top that decides whether an event
actually needs a human response.

Built for the [AMD Developer Hackathon: ACT II](https://lablab.ai/ai-hackathons/amd-developer-hackathon-act-ii)
(lablab.ai), Track 3 (Unicorn Track), by team **Ocarina with Downtime**.

## The idea

WiFi signals bend, reflect and scatter around a human body as it moves. A CNN-LSTM model
trained on CSI time series learns to tell a fall apart from lying down, sitting, walking or a
normal transition — without a single frame of video or any device worn by the person being
monitored.

The differentiator versus academic CSI research: before anything reaches a human, an **LLM
reasoning layer (Gemma via Fireworks AI)** looks at the detected event plus context — time of
day, how long the person has been immobile, recent activity history, the elderly person's
profile — and decides:

- **IGNORE** — not worth surfacing
- **OBSERVE** — log it, keep watching
- **ALERT** — generate an emergency summary for responders and notify the family caregiver

**Safety guardrail (this is WiFall Watch's core thesis):** the LLM reasons, but safety never
depends on it. A high-confidence fall combined with long immobility **always** triggers an
alert, even if the LLM call fails, times out, or returns garbage.

## Architecture

```text
[Public CSI datasets / ESP32 (optional live demo)]
        │
        ▼
[1. Data Pipeline]        CSI preprocessing: denoising, normalization,
        │                 sliding window, PCA
        ▼
[2. Detection Model]      CNN-LSTM · PyTorch + ROCm · trained on AMD Instinct GPUs
        │                 classes: fall / lying / idle / transition / walking
        ▼
[3. Inference Service]    FastAPI consuming the CSI stream (replay or live)
        │
        ▼
[4. Reasoning Layer]      Gemma via Fireworks AI — event + context in,
        │                 {decision, confidence, justification, summary} JSON out
        ▼
[5. Alert Engine]         AI-generated emergency summary + mock caregiver notification
        │
        ▼
[6. Dashboard]            Next.js — live signal chart, activity timeline,
                          elderly status card, LLM decision log, demo scenario buttons
```

Everything ships as Docker Compose services. Inference runs on CPU for the public demo — only
model training needs the GPU.

## Tech stack

| Layer | Tech |
|---|---|
| Training | PyTorch + ROCm on AMD Instinct GPUs (AMD Developer Cloud) |
| Detection model | CNN-LSTM on WiFi CSI time series (fallback: classic CSI features + Random Forest) |
| Reasoning | Gemma via Fireworks AI, behind a swappable client |
| Backend | Python, FastAPI (`/stream/start`, `/events`, `/status`, `/alerts`) |
| Frontend | Next.js / React |
| Infra | Docker, Docker Compose |

## Repo structure

```text
/model      # CSI preprocessing, CNN-LSTM training, exported model + inference script
/api        # FastAPI backend: inference service, Fireworks/Gemma client, alert engine
/dashboard  # Next.js monitoring dashboard
/infra      # Dockerfiles, docker-compose, deployment configs
/data       # dataset documentation and (gitignored) raw/processed data
/docs       # API contract, architecture notes, brand assets, submission materials
```

> Not all of these exist yet — the folder scaffolding lands in
> [#10](https://github.com/leonardogouvea/ai-hackathon/issues/10).

## Getting started

> **TODO — placeholder.** Real setup steps land once the FastAPI skeleton
> ([#24](https://github.com/leonardogouvea/ai-hackathon/issues/24)), docker-compose
> ([#35](https://github.com/leonardogouvea/ai-hackathon/issues/35)) and clean-machine validation
> ([#37](https://github.com/leonardogouvea/ai-hackathon/issues/37)) are done. Until then this is
> a sketch of the intended flow, not a working command.

```bash
git clone https://github.com/leonardogouvea/ai-hackathon.git wifallwatch
cd wifallwatch

cp .env.example .env    # TODO: set FIREWORKS_API_KEY once .env.example exists (#10)

docker compose up       # TODO: brings up api + dashboard + replay (#35)
```

- Dashboard: TODO (expected `http://localhost:3000`)
- API docs: TODO (expected `http://localhost:8000/docs`)
- Public demo URL: TODO — see [#36](https://github.com/leonardogouvea/ai-hackathon/issues/36)

## Demo

The demo runs entirely from **pre-recorded CSI replay** — never live capture — via two buttons
on the dashboard:

- **Simulate fall** — a labeled real-fall CSI clip
- **Simulate false positive** — a fast-sit-down / near-fall clip the system correctly does
  *not* alert on

Links (TODO, filled in as each is ready):
- Video walkthrough: TODO ([#53](https://github.com/leonardogouvea/ai-hackathon/issues/53))
- Live public demo: TODO ([#36](https://github.com/leonardogouvea/ai-hackathon/issues/36))
- Slides (PDF): TODO ([#54](https://github.com/leonardogouvea/ai-hackathon/issues/54))

## Documentation

Deeper docs live under [`/docs`](./docs) (folder pending [#10](https://github.com/leonardogouvea/ai-hackathon/issues/10)):

- [`/docs/api-contract.md`](./docs/api-contract.md) — REST/streaming API + Gemma JSON contract
  (TODO: [#14](https://github.com/leonardogouvea/ai-hackathon/issues/14))
- [`/data/README.md`](./data/README.md) — dataset choice and rationale
  (TODO: [#17](https://github.com/leonardogouvea/ai-hackathon/issues/17))
- [`/docs/assets/brand`](./docs/assets/brand) — visual identity and cover image
  (TODO: [#40](https://github.com/leonardogouvea/ai-hackathon/issues/40),
  [#49](https://github.com/leonardogouvea/ai-hackathon/issues/49))

## Roadmap — Zero-Hardware Deployment

The hackathon version runs on a dedicated mini-device (Raspberry Pi or WiFall Watch Hub)
plugged in at home. The product roadmap eliminates that requirement for most customers:

```
Customer opens the WiFall Watch app
        │
        ├── "Checking your router..."
        │
        ├── Router IS compatible (OpenWrt + CSI-capable chipset)
        │         └── App installs WiFall Watch directly on the router via SSH
        │             Zero extra hardware purchased — 2-minute setup
        │
        └── Router is NOT compatible
                  └── "We recommend the WiFall Watch Hub ($49)"
                      Pre-configured device, plug-and-play
```

**Why this works:** WiFi CSI is captured by the router's own chip — the signal already
travels through the room. On routers running [OpenWrt](https://openwrt.org/) (TP-Link,
Asus, Netgear and ~1,000+ compatible models), a software package can expose that CSI data
to WiFall Watch's inference engine running locally on the router itself. No extra hardware,
no cloud dependency, full privacy — the caregiver's app just receives the alert.

**Dual revenue model (Nest-style):**
- SaaS subscription for all users (monitoring + caregiver alerts)
- Hardware sales for the ~40% of homes with incompatible routers

Planned post-hackathon issues: router compatibility API (#85), OpenWrt CSI module (#86),
auto-install script (#87), compatibility onboarding UI (#88), hardware recommendation screen (#89).

---

## Honest limitations

We'd rather say this upfront than have it discovered:

- **Environment sensitivity.** CSI models trained in one room degrade in another. Roadmap
  answer: per-home automatic calibration (out of scope for the hackathon submission).
- **Not a medical device.** This is positioned as an assistive alert system. It makes no
  diagnostic claims and is not a substitute for medical monitoring.

## Team

| Member | Role |
|---|---|
| Leo — [@leonardogouvea](https://github.com/leonardogouvea) | Backend, ML pipeline, model training, Gemma/Fireworks integration, alert engine |
| Fernando — [@FernandSa](https://github.com/FernandSa) | AMD Developer Cloud, Docker, deployment, CI, README |
| João — [@jpsoaresXy](https://github.com/jpsoaresXy) | Dashboard (Next.js), visual identity, demo UX |

Team **Ocarina with Downtime** on [lablab.ai](https://lablab.ai/ai-hackathons/amd-developer-hackathon-act-ii).

## License

MIT — see [`LICENSE`](./LICENSE). <!-- TODO: add LICENSE file, tracked in #10 -->
