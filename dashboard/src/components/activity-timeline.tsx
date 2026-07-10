import { activityLabel, type TimelineEntry } from "@/lib/scenarios";

const dotTone: Record<TimelineEntry["activity"], string> = {
  fall: "bg-alarm",
  lying: "bg-watch",
  idle: "bg-calm",
  transition: "bg-watch",
  walking: "bg-calm",
};

/** Recent activity classifications, most-recent last — a stand-in for /status's history. */
export function ActivityTimeline({ entries }: { entries: TimelineEntry[] }) {
  return (
    <div className="flex w-full flex-col items-center gap-2 rounded border border-rule px-4 py-3 sm:w-56">
      <div className="flex items-center">
        {entries.map((entry, i) => (
          <div key={i} className="flex items-center">
            {i > 0 && <div className="h-px w-3 bg-rule" aria-hidden="true" />}
            <span
              className={`size-2 rounded-full ${
                i === entries.length - 1 ? dotTone[entry.activity] : "bg-rule"
              }`}
            />
          </div>
        ))}
      </div>
      <p className="text-center font-sans text-[11px] text-ink/70">
        {entries.map((entry) => activityLabel[entry.activity]).join(" → ")}
      </p>
      {entries.length > 0 && (
        <p className="text-center font-sans text-[11px] text-ink/50">
          {activityLabel[entries[entries.length - 1].activity]} at{" "}
          {entries[entries.length - 1].timestamp}
        </p>
      )}
    </div>
  );
}
