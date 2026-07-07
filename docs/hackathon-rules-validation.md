# Hackathon Rules Validation (Post-Kickoff)

Validates the architecture and plan in `CLAUDE.md` against the official, revealed rules of the
[AMD Developer Hackathon: ACT II](https://lablab.ai/ai-hackathons/amd-developer-hackathon-act-ii),
per issue #16. Checked 2026-07-07 (Day 1/2, right after kickoff).

lablab.ai blocks direct automated fetches (403), so the page was read via a text-extraction
proxy and cross-checked against the AMD blog post and general search results. One source
(`amd.com/.../build-across-the-ai-stack...`) turned out to describe a **different, earlier**
event ("AMD Developer Hackathon", May 4–10 2026, $20k pool, four different tracks) and was
discarded — it's easy to confuse with ACT II since AMD/lablab reuse the branding, worth flagging
so nobody on the team cites it by mistake.

## What we assumed vs. what's actually confirmed

| Item | CLAUDE.md assumption | Confirmed official rule | Match? |
|---|---|---|---|
| Track | Track 3, "Unicorn Track" — open, judged on creativity/originality/completeness/product potential/AMD platform use | Confirmed: Track 3 "Unicorn Track" — "open-ended track emphasizing creativity, originality, and startup potential using AMD GPUs and/or Fireworks AI"; judged on **Creativity and Originality, Product/Market Potential, Completeness, Use of AMD Platforms** | ✅ exact match |
| Track 3 prize | $2,500 / $1,500 / $1,000 | Confirmed: 1st $2,500, 2nd $1,500, 3rd $1,000 | ✅ exact match |
| Gemma prize | "Best AMD-Hosted Gemma Project" — $2,000 | Confirmed: "Best AMD-Hosted Gemma Project" — $2,000 | ✅ exact match |
| Max potential prize | $4,500 | $2,500 + $2,000 = $4,500 | ✅ matches |
| Submission deadline | Sat Jul 11, ~5–6pm CEST; internal target 2pm CEST | Jul 11, 2026, 15:00 UTC = **17:00 CEST** | ✅ matches the stated range exactly; our 2pm CEST internal target leaves a real 3-hour safety margin |
| License | MIT required | Confirmed: "Submissions must be original and MIT-compliant" | ✅ match |
| Submission requirements | Public repo w/ setup instructions, containerized, public demo URL, video, slides, cover image, title/descriptions/tags | Confirmed: public GitHub repo with setup instructions, "all submissions must be containerized," cover image, video presentation, slide presentation, working application URL | ✅ match |
| Compute/model constraints | AMD Developer Cloud (training) + Gemma via Fireworks AI (reasoning) | Confirmed explicitly: **"For this hackathon, Gemma is accessed through Fireworks AI and AMD Developer Cloud"** — this is the sanctioned path, not a workaround, and Fireworks itself runs on AMD hardware, which is what makes a Fireworks-hosted Gemma count toward "AMD-Hosted" | ✅ match, and de-risks our #4/#27 approach specifically |
| Team size / eligibility | 3-person team | No team size cap found; "anyone with a passion for AI is welcome" | ✅ no conflict |

## Adjustments required

**None.** Every part of the architecture, tech stack, and submission plan in `CLAUDE.md` holds
up against the rules as revealed post-kickoff. No new issues were opened as a result of this
validation, since nothing requires a plan change — this is a genuine "confirmed as-is" outcome,
not a shortcut.

One clarification worth remembering going forward: the "AMD-Hosted" in the Gemma prize name
refers to Fireworks running on AMD hardware, not a requirement to self-host Gemma on our own
AMD Developer Cloud instance. Worth restating explicitly in the pitch (#47/#48) so judges don't
have to infer it.

## Team sign-off

Per the acceptance criteria, all three members should confirm the plan is still viable before
we proceed past Day 1. Check off once you've read this doc and agree:

- [ ] Leo
- [ ] Fernando
- [ ] João
