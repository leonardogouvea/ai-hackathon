# Visual identity — WiFall Watch

Per [#40](https://github.com/leonardogouvea/ai-hackathon/issues/40) and the design brief in
epic [#6](https://github.com/leonardogouvea/ai-hackathon/issues/6): health-tech, calm,
trustworthy, dark-mode-friendly (films well for the demo video), unmistakable ALERT state,
never looks like a raw developer/JSON tool.

## Concept

The product's whole differentiator is invisible sensing — WiFi radio waves bending around a
body, read by a CNN-LSTM, translated into plain language by an LLM. The identity is built on
that: a **signal ripple** (concentric arcs, like a radar ping) instead of a corporate WiFi-bars
icon, and a **typography split that mirrors the product's own pipeline** — a monospace face
for raw signal/data, a warm serif for the human-readable reasoning layered on top of it.

## Color

| Token | Hex | Use |
|---|---|---|
| `ink` | `#0E1116` | page background — the dark room being watched over |
| `surface` | `#171C24` | cards / panels, one step up from `ink` |
| `mist` | `#E7EAEE` | primary text — cool off-white, not warm paper cream |
| `line` | `#2A313C` | borders, dividers, dashed placeholders |
| `signal` | `#4EC9B0` | teal — idle / IGNORE / "all is fine" |
| `watch` | `#E8A23D` | amber — OBSERVE |
| `alarm` | `#DB4C40` | warm red — ALERT / guardrail |

`signal` → `watch` → `alarm` is not decorative — it's the same three states the Gemma
reasoning layer outputs (`IGNORE` / `OBSERVE` / `ALERT`), so the color *is* the content.

## Type

| Role | Face | Where |
|---|---|---|
| Human / display | [Fraunces](https://fonts.google.com/specimen/Fraunces) | product wordmark, elderly person's name, LLM justification quotes |
| UI chrome | [Space Grotesk](https://fonts.google.com/specimen/Space+Grotesk) | nav, buttons, labels, section headings |
| Data / utility | [IBM Plex Mono](https://fonts.google.com/specimen/IBM+Plex+Mono) | timestamps, confidence scores, activity classes, badges |

Fraunces only ever appears where a human is being described or quoted, never in UI chrome —
it stays a signal of "this is the reasoning layer talking," not a general display face.

## Signature mark

Concentric ripple arcs radiating from a solid center dot — the physical mechanism of CSI
sensing turned into a mark. Two states, matching the two wireframe states from #39:

- **idle** — even, calm arcs in `signal` teal
- **alert** — single sharp, asymmetric spike in `alarm` red, breaking the rhythm

Source: [`logo-mark.svg`](./logo-mark.svg) (idle) / [`logo-mark-alert.svg`](./logo-mark-alert.svg) (alert).
Reused as the live CSI panel's visual treatment, not just the logo.

## Product name

"WiFall Watch" — already in use on the approved wireframe (#39) and consistent with the team's
name decision in #15 (agreed on a name, "not Guardian").
