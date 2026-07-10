import { SignalMark } from "@/components/signal-mark";

type SignalQuality = "strong" | "weak" | "lost";

const qualityLabel: Record<SignalQuality, string> = {
  strong: "Strong",
  weak: "Weak",
  lost: "Lost",
};

const qualityTone: Record<SignalQuality, string> = {
  strong: "bg-calm/15 text-calm-strong",
  weak: "bg-watch/15 text-watch-strong",
  lost: "bg-alarm/15 text-alarm-strong",
};

const qualityHover: Record<SignalQuality, string> = {
  strong: "hover:bg-calm/25",
  weak: "hover:bg-watch/25",
  lost: "hover:bg-alarm/25",
};

const qualityDetail: Record<SignalQuality, string> = {
  strong: "3 sensors reporting",
  weak: "1 of 3 sensors reporting",
  lost: "No sensors reporting",
};

const qualityMarkState: Record<SignalQuality, "idle" | "watch" | "alert"> = {
  strong: "idle",
  weak: "watch",
  lost: "alert",
};

/**
 * System/connection status — distinct from the elderly-status card above.
 * Native <details> so it's keyboard-accessible without extra JS state.
 */
export function SignalStatusBadge({
  quality = "strong",
}: {
  quality?: SignalQuality;
}) {
  return (
    <details className="relative">
      <summary
        className={`flex touch-manipulation cursor-pointer items-center gap-2 rounded-full px-3 py-1.5 font-sans text-xs font-medium transition-colors marker:content-none focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-cream [&::-webkit-details-marker]:hidden ${qualityTone[quality]} ${qualityHover[quality]}`}
      >
        <SignalMark state={qualityMarkState[quality]} size={14} decorative />
        Signal: {qualityLabel[quality]}
      </summary>
      <div className="absolute right-0 z-10 mt-2 w-56 rounded-lg border border-rule bg-panel p-3 font-sans text-xs text-ink/70 shadow-lg">
        <p>{qualityDetail[quality]}</p>
        <p className="mt-1 text-ink/70">Updated 2s ago</p>
      </div>
    </details>
  );
}
