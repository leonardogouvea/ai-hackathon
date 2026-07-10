"use client";

import { useState } from "react";
import { ActivityTimeline } from "@/components/activity-timeline";
import { Pill } from "@/components/pill";
import { PlayIcon } from "@/components/play-icon";
import { SignalMark } from "@/components/signal-mark";
import { SignalStatusBadge } from "@/components/signal-status-badge";
import { SignalWaveform } from "@/components/signal-waveform";
import { activityLabel, scenarios, type Decision, type ScenarioKey } from "@/lib/scenarios";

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

const buttonClass =
  "flex w-full touch-manipulation items-center justify-center gap-2 rounded-md bg-ink px-4 py-2 font-sans text-sm font-medium text-panel transition-colors hover:bg-ink/90 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-cream lg:w-auto";

function formatImmobility(seconds: number | null): string {
  if (seconds === null) return "Moving";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `Still for ${m}:${s.toString().padStart(2, "0")}`;
}

export default function Home() {
  const [scenario, setScenario] = useState<ScenarioKey>("idle");
  const state = scenarios[scenario];
  const waveformTone = state.lastDecision === "ALERT" ? "alarm" : "calm";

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
            <button className={buttonClass} onClick={() => setScenario("real_fall")}>
              <PlayIcon />
              Simulate a fall
            </button>
            <button className={buttonClass} onClick={() => setScenario("false_positive")}>
              <PlayIcon />
              Simulate a false alarm
            </button>
          </div>
        </header>

        <section className="flex flex-col gap-4 rounded-lg border border-rule bg-panel p-5 shadow-sm sm:flex-row sm:items-center">
          <div className="flex flex-1 items-start gap-4 sm:items-center">
            <div className="flex size-12 flex-none items-center justify-center rounded-full border border-dashed border-rule font-sans text-xs text-ink/70 sm:size-16">
              photo
            </div>
            <div className="min-w-0 flex-1">
              <h2 className="font-display text-lg font-semibold text-ink">
                Maria, 82 <span className="text-ink/70">· low mobility</span>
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
        </section>

        <section className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
          <div className="flex flex-col gap-3 rounded-lg border border-rule bg-panel p-4 shadow-sm">
            <h2 className="font-sans text-xs font-medium uppercase tracking-wide text-ink/70">
              Live signal
            </h2>
            <div className="h-40 rounded border border-rule p-3">
              <SignalWaveform samples={state.waveform} tone={waveformTone} />
            </div>
          </div>

          <div className="flex flex-col gap-3 rounded-lg border border-rule bg-panel p-4 shadow-sm">
            <h2 className="font-sans text-xs font-medium uppercase tracking-wide text-ink/70">
              Notifications
            </h2>
            <ul className="flex flex-col gap-2">
              {state.notifications.map((entry) => (
                <li key={entry.time} className="rounded border border-rule p-2.5">
                  <div className="flex items-center justify-between">
                    <Pill size="sm" tone={decisionTone[entry.decision]}>
                      {decisionLabel[entry.decision]}
                    </Pill>
                    <span className="font-sans text-[11px] text-ink/70 tabular-nums">
                      {entry.time}
                    </span>
                  </div>
                  <p className="mt-1.5 font-display text-sm font-medium italic text-ink/80">
                    &ldquo;{entry.justification}&rdquo;
                  </p>
                </li>
              ))}
            </ul>
          </div>
        </section>
      </main>
    </div>
  );
}
