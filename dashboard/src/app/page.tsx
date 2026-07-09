import { SignalMark } from "@/components/signal-mark";

const decisionLog = [
  { decision: "OBSERVE", time: "14:31", note: "logging only" },
  { decision: "IGNORE", time: "14:28", note: "no concern" },
] as const;

const decisionTone: Record<(typeof decisionLog)[number]["decision"], string> = {
  OBSERVE: "border-watch text-watch",
  IGNORE: "border-line text-mist/70",
};

export default function Home() {
  return (
    <div className="flex flex-1 justify-center px-4 py-10 sm:px-8">
      <main className="flex w-full max-w-4xl flex-col gap-5">
        <header className="flex items-center justify-between gap-4 border-b border-line pb-5">
          <div className="flex items-center gap-3">
            <SignalMark state="idle" />
            <span className="font-display text-xl font-semibold text-mist">
              WiFall Watch
            </span>
          </div>
          <div className="flex gap-3">
            <button className="rounded-full border border-line px-4 py-2 font-sans text-sm font-medium text-mist transition-colors hover:border-signal hover:text-signal">
              ▶ Simulate fall
            </button>
            <button className="rounded-full border border-line px-4 py-2 font-sans text-sm font-medium text-mist transition-colors hover:border-signal hover:text-signal">
              ▶ Simulate false positive
            </button>
          </div>
        </header>

        <section className="flex flex-col gap-4 rounded-lg border border-line bg-surface p-5 sm:flex-row sm:items-center">
          <div className="flex size-16 flex-none items-center justify-center rounded-full border border-dashed border-line font-mono text-xs text-mist/50">
            photo
          </div>
          <div className="flex-1">
            <p className="font-display text-lg font-semibold text-mist">
              Maria, 82 <span className="text-mist/50">· mobility: low</span>
            </p>
            <div className="mt-2 flex flex-wrap items-center gap-4">
              <span className="rounded-full border border-line px-3 py-0.5 font-mono text-xs text-mist">
                activity: idle
              </span>
              <span className="font-mono text-xs text-mist/60">
                immobility: 0:42
              </span>
              <span className="font-mono text-xs text-mist/60">
                last decision: OBSERVE
              </span>
            </div>
          </div>
          <div className="flex h-[52px] w-full items-center justify-center gap-2 rounded border border-dashed border-line font-mono text-xs text-mist/40 sm:w-56">
            ─●───●──●─ timeline
          </div>
        </section>

        <section className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
          <div className="flex flex-col gap-3 rounded-lg border border-line bg-surface p-4">
            <p className="font-sans text-xs font-semibold uppercase tracking-wide text-mist/50">
              Live CSI signal
            </p>
            <div className="flex h-40 items-center justify-center rounded border border-dashed border-line">
              <SignalMark state="idle" size={56} className="opacity-70" />
            </div>
          </div>

          <div className="flex flex-col gap-3 rounded-lg border border-line bg-surface p-4">
            <p className="font-sans text-xs font-semibold uppercase tracking-wide text-mist/50">
              LLM decision log
            </p>
            <ul className="flex flex-col gap-2">
              {decisionLog.map((entry) => (
                <li
                  key={entry.time}
                  className={`rounded border border-dashed p-2.5 ${decisionTone[entry.decision]}`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium ${decisionTone[entry.decision]}`}
                    >
                      {entry.decision}
                    </span>
                    <span className="font-mono text-[11px] text-mist/40">
                      {entry.time}
                    </span>
                  </div>
                  <p className="mt-1.5 font-display text-sm italic text-mist/80">
                    &ldquo;{entry.note}&rdquo;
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
