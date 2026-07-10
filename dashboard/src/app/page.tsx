"use client";

import { useEffect, useState } from "react";
import { ActivityTimeline } from "@/components/activity-timeline";
import { Pill } from "@/components/pill";
import { PlayIcon } from "@/components/play-icon";
import { SignalMark } from "@/components/signal-mark";
import { SignalStatusBadge } from "@/components/signal-status-badge";
import { SignalWaveform } from "@/components/signal-waveform";
import { startReplay } from "@/lib/api";
import {
  activityLabel,
  DEMO_ELDERLY_PROFILE,
  scenarios,
  type Decision,
  type DecisionSource,
  type ScenarioKey,
  type ScenarioState,
} from "@/lib/scenarios";
import { useLiveSession } from "@/lib/use-live-session";

/**
 * Wire values from the Gemma reasoning layer (see /docs/api-contract.md).
 * Labels below are what a caregiver sees — not the raw API vocabulary.
 */
const decisionLabel: Record<Decision, string> = {
  IGNORE: "Clear",
  OBSERVE: "Watching",
  ALERT: "Alert",
};

const decisionTone: Record<Decision, string> = {
  IGNORE: "bg-calm/15 text-calm-strong",
  OBSERVE: "bg-watch/15 text-watch-strong",
  ALERT: "bg-alarm/15 text-alarm-strong",
};

// The reasoning log is the product's key differentiator (per #44's product
// thesis) — a guardrail/manual override means the LLM either disagreed or
// wasn't in the loop, so it gets a visually distinct, more alarming accent
// than a routine LLM-sourced entry.
const sourceLabel: Record<DecisionSource, string> = {
  llm: "Gemma reasoning",
  guardrail: "Guardrail override",
  manual: "Manual override",
};

const sourceAccent: Record<DecisionSource, string> = {
  llm: "border-l-ink/20",
  guardrail: "border-l-alarm",
  manual: "border-l-alarm",
};

const buttonClass =
  "flex w-full touch-manipulation items-center justify-center gap-2 rounded-md bg-ink px-4 py-2 font-sans text-sm font-medium text-panel transition-colors hover:bg-ink/90 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-cream disabled:opacity-50 disabled:cursor-not-allowed lg:w-auto";

function formatImmobility(seconds: number | null): string {
  if (seconds === null) return "Moving";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `Still for ${m}:${s.toString().padStart(2, "0")}`;
}

function readScenarioFromLocation(): ScenarioKey {
  const param = new URLSearchParams(window.location.search).get("scenario");
  return param === "real_fall" || param === "false_positive" ? param : "idle";
}

export default function Home() {
  const [scenario, setScenario] = useState<ScenarioKey>("idle");
  const [isStarting, setIsStarting] = useState(false);
  const mockState = scenarios[scenario];
  const { samples, activityClass, sessionActive, timeline, status, notifications } = useLiveSession();
  const isRunning = isStarting || sessionActive;

  // Prefer live data once a real prediction has arrived; otherwise fall back
  // to the button-driven mock state (same rule already used for Motion below).
  const state: ScenarioState = status.currentActivity
    ? {
        ...mockState,
        currentActivity: status.currentActivity,
        immobilityDurationSeconds: status.immobilityDurationSeconds,
        lastDecision: status.lastDecision ?? "OBSERVE",
        timeline,
        notifications,
      }
    : mockState;

  async function handleSimulate(key: Exclude<ScenarioKey, "idle">) {
    setScenario(key);
    setIsStarting(true);
    try {
      await startReplay(key);
    } catch (err) {
      // Network error or a stray 409 (session already running) — the mock
      // preview above already reflects the click either way, so just make
      // sure the buttons don't stay stuck disabled. Logged (not surfaced in
      // the UI) so a failed start during a live demo is at least debuggable.
      console.error("Failed to start replay:", err);
    } finally {
      setIsStarting(false);
    }
  }

  // Deep-link the active scenario so a demo run can be reloaded or shared
  // mid-recording, e.g. ?scenario=real_fall. Deliberately deferred to an
  // effect rather than a useState lazy initializer: this page is statically
  // prerendered, so reading window.location during render would return a
  // different value at build time vs. on the client and cause a hydration
  // mismatch. Reading it post-mount avoids that at the cost of one extra
  // render right after mount.
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setScenario(readScenarioFromLocation());
  }, []);

  useEffect(() => {
    const url = new URL(window.location.href);
    if (scenario === "idle") {
      url.searchParams.delete("scenario");
    } else {
      url.searchParams.set("scenario", scenario);
    }
    window.history.replaceState(null, "", url);
  }, [scenario]);

  return (
    <div className="flex flex-1 justify-center px-4 py-10 sm:px-8">
      <main className="flex w-full max-w-4xl flex-col gap-5">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-rule pb-5">
          <div className="flex items-center gap-3">
            <SignalMark state="idle" decorative />
            <h1 className="font-display text-xl font-bold text-ink">
              WiFall Watch
            </h1>
          </div>

          <SignalStatusBadge quality="strong" />

          <div className="hidden h-6 w-px bg-rule lg:block" aria-hidden="true" />

          <div className="flex w-full flex-col gap-2 lg:w-auto lg:flex-row">
            <button
              className={buttonClass}
              disabled={isRunning}
              onClick={() => handleSimulate("real_fall")}
            >
              <PlayIcon />
              {/* scenario stays "idle" if a reload seeded isRunning from
                  /status before any button was clicked or SSE data arrived —
                  in that case we don't know which demo is running, so both
                  buttons say so rather than only one guessing wrong. */}
              {isRunning && (scenario === "real_fall" || scenario === "idle") ? "Running…" : "Simulate a fall"}
            </button>
            <button
              className={buttonClass}
              disabled={isRunning}
              onClick={() => handleSimulate("false_positive")}
            >
              <PlayIcon />
              {isRunning && (scenario === "false_positive" || scenario === "idle") ? "Running…" : "Simulate a false alarm"}
            </button>
          </div>
        </header>

        <p aria-live="polite" className="sr-only">
          {activityLabel[state.currentActivity]}. {decisionLabel[state.lastDecision]}.
        </p>

        <section className="flex flex-col gap-4 rounded-lg border border-rule bg-panel p-5 shadow-sm">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <div className="flex flex-1 items-start gap-4 sm:items-center">
              <div className="flex size-12 flex-none items-center justify-center rounded-full border border-dashed border-rule font-sans text-xs text-ink/70 sm:size-16">
                photo
              </div>
              <div className="min-w-0 flex-1">
                <h2 className="font-display text-lg font-semibold text-ink">
                  {DEMO_ELDERLY_PROFILE.name}, {DEMO_ELDERLY_PROFILE.age}{" "}
                  <span className="text-ink/70">· {DEMO_ELDERLY_PROFILE.mobility_level} mobility</span>
                </h2>
                <div className="mt-2 flex flex-wrap items-center gap-4">
                  <Pill>{activityLabel[state.currentActivity]}</Pill>
                  <span className="font-sans text-xs text-ink/70">
                    {formatImmobility(state.immobilityDurationSeconds)}
                  </span>
                  <Pill tone={decisionTone[state.lastDecision]}>
                    {decisionLabel[state.lastDecision]}
                  </Pill>
                </div>
              </div>
            </div>
            <ActivityTimeline entries={state.timeline} />
          </div>

          <div className="border-t border-rule pt-4">
            <p className="font-sans text-xs font-medium uppercase tracking-wide text-ink/70">
              Motion
            </p>
            <div className="mt-2 flex h-16 w-full items-center justify-center rounded border border-dashed border-rule">
              {samples.length > 0 ? (
                <SignalWaveform samples={samples} activityClass={activityClass} />
              ) : (
                <p className="font-sans text-xs text-ink/50">Waiting for signal…</p>
              )}
            </div>
          </div>
        </section>

        <section className="flex flex-col gap-3 rounded-lg border border-rule bg-panel p-4 shadow-sm">
          <h2 className="font-sans text-xs font-medium uppercase tracking-wide text-ink/70">
            Decision log
          </h2>
          {state.notifications.length === 0 && (
            <p className="font-sans text-xs text-ink/50">Waiting for the first decision…</p>
          )}
          <ul className="flex flex-col gap-3">
            {state.notifications.map((entry) => (
              <li
                key={entry.id}
                className={`rounded border border-rule border-l-4 bg-cream/40 p-3 ${sourceAccent[entry.decisionSource]}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Pill size="sm" tone={decisionTone[entry.decision]}>
                      {decisionLabel[entry.decision]}
                    </Pill>
                    <span className="font-sans text-[11px] font-medium text-ink/70 tabular-nums">
                      {Math.round(entry.confidence * 100)}%
                    </span>
                  </div>
                  <span className="font-sans text-[11px] text-ink/70 tabular-nums">
                    {entry.time}
                  </span>
                </div>
                <p className="mt-2 font-display text-base font-semibold text-ink">
                  {entry.summary || entry.justification}
                </p>
                {entry.summary && (
                  <p className="mt-1 font-display text-sm italic text-ink/70">
                    &ldquo;{entry.justification}&rdquo;
                  </p>
                )}
                <p className="mt-1.5 font-sans text-[11px] font-medium uppercase tracking-wide text-ink/50">
                  {sourceLabel[entry.decisionSource]}
                </p>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </div>
  );
}
