# Visual identity — WiFall Watch

Per [#40](https://github.com/leonardogouvea/ai-hackathon/issues/40) and the design brief in
epic [#6](https://github.com/leonardogouvea/ai-hackathon/issues/6): health-tech, calm,
trustworthy, unmistakable ALERT state, never looks like a raw developer/JSON tool.

**Revision history:**
1. First pass: cool navy-black + teal/amber + a dashed radar-ring mark + monospace everywhere.
   Read as an engineering ops dashboard.
2. Second pass ("the porch light"): warm dark-brown palette, solid glow mark, dropped
   monospace. Still dark, still didn't feel comfortable to the person who has to look at it —
   the audience is families, caregivers, and older adults, not a NOC.
3. Third pass: light, airy, warm — grounded in a reference the team liked (a caregiving
   product with a soft blush/white gradient background, a confident green accent, an editorial
   serif headline, and hand-drawn warmth). The original dashed ripple mark came back too — it
   was never the problem, the dark palette was.
4. **This pass**: reviewed against a generic minimalist/editorial UI protocol (Notion/Linear
   style — pastel-filled tags, solid dark CTAs, neutral grays). Most of that protocol conflicts
   with choices already made deliberately for this audience (no monospace, a visible warm glow
   instead of a near-invisible one) and wasn't adopted wholesale. Two points from it were
   genuine improvements, adopted: badges switched from color-outline to filled pastel (reads
   faster at a glance, and matches what the original reference image actually did), and the two
   demo buttons switched from outlined pills to solid filled buttons — the reference's own
   "Learn More" button was a solid fill, not an outline, so this brings us back in line with it.

## Concept

Light reads as comfortable and legible by default — especially for older eyes, dark text on a
light ground beats light text on dark for sustained reading. The page background is a soft
warm cream with a faint blush glow in the corner, echoing the reference's gradient without
copying it outright. Everything sits on crisp white cards for contrast.

## Color

| Token | Hex | Use |
|---|---|---|
| `cream` | `#FCF9F5` | page background — warm, soft, not stark white |
| `panel` | `#FFFFFF` | cards, floating clearly above the cream page |
| `ink` | `#241F1A` | primary text — warm near-black, high contrast on cream/panel |
| `rule` | `#E7DFD3` | borders, dividers, dashed placeholders |
| `blush` | `#F6DEE2` | decorative-only ambient glow behind the hero card; never used for text or borders |
| `calm` | `#1E9E5C` | confident green — the brand color, and idle / IGNORE / "all is well" |
| `watch` | `#CB8424` | warm gold — OBSERVE |
| `alarm` | `#D14B3F` | warm red — ALERT / guardrail |
| `calm-strong` / `watch-strong` / `alarm-strong` | `#19864E` / `#A36A1D` / `#D0473B` | darker text-only variants, used on top of the pale `bg-*/15` badge fills |

`calm` → `watch` → `alarm` is not decorative — it's the same three states the Gemma reasoning
layer outputs (`IGNORE` / `OBSERVE` / `ALERT`), so the color *is* the content. The three hues
are spread across the wheel (green/gold/red), and every badge pairs color with a plain-English
word, so color is reinforcement, never the only signal.

Badges are a pale fill of the base hue (`bg-calm/15`, etc.) with the darker `-strong` variant
as text — the base hues alone measured 2.65–4.38:1 as solid text on white, below the 4.5:1
WCAG AA minimum for small text; the `-strong` variants clear 4.5:1. The base hues stay in use
for icon strokes and the signature mark, where the 3:1 non-text minimum applies instead.

## Type

| Role | Face | Where |
|---|---|---|
| Human / display | [Fraunces](https://fonts.google.com/specimen/Fraunces) | product wordmark, elderly person's name, LLM justification quotes |
| Everything else | [Figtree](https://fonts.google.com/specimen/Figtree) | nav, buttons, labels, timestamps, badges |

No monospace — this product has no audience for whom "raw data" styling is the point. Fraunces
carries the confident, editorial-headline feel from the reference; it only appears where a
human is being described or quoted, never in UI chrome.

## Buttons

Solid `ink` fill, `panel` (white) text, `rounded-md` — not the pill-outline shape used earlier.
Both demo buttons carry equal weight (neither is more "primary" than the other), so both get
the same solid treatment. Icons are inline SVG (`PlayIcon`), not the `▶` character — a text
glyph like that can render as a colored emoji glyph on some platforms/fonts, which an SVG never
will.

## Signature mark

Concentric dashed ripple arcs radiating from a solid center dot — the physical mechanism of
CSI sensing (radio waves bending around a body) turned into a mark. This is the original mark
shape, kept as-is because it was never the part that felt wrong — just recolored:

- **idle** — even, calm arcs in `calm` green
- **watch** — same even arcs, recolored `watch` gold; used when a state is worth attention but
  not alarm (e.g. the signal-status badge's "weak" signal tier)
- **alert** — single sharp, asymmetric spike in `alarm` red, breaking the rhythm

Source: [`logo-mark.svg`](./logo-mark.svg) (idle) / [`logo-mark-alert.svg`](./logo-mark-alert.svg) (alert).
Reused beyond the header logo in the signal-status badge's icon. The live CSI chart itself is
out of scope for #40/#41; when it lands, it should reuse this same mark rather than a new one.

## Product name

"WiFall Watch" — already in use on the approved wireframe (#39) and consistent with the team's
name decision in #15 (agreed on a name, "not Guardian").
