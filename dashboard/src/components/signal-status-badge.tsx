"use client";

import { useEffect, useRef, useState } from "react";
import { CloseIcon } from "@/components/close-icon";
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

/** System/connection status — distinct from the elderly-status card above. */
export function SignalStatusBadge({
  quality = "strong",
}: {
  quality?: SignalQuality;
}) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;

    function handlePointerDown(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-controls="signal-status-detail"
        className={`flex touch-manipulation cursor-pointer items-center gap-2 rounded-full px-3 py-1.5 font-sans text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-cream ${qualityTone[quality]} ${qualityHover[quality]}`}
      >
        <SignalMark state={qualityMarkState[quality]} size={14} decorative />
        Signal: {qualityLabel[quality]}
      </button>

      {open && (
        <div
          id="signal-status-detail"
          className="absolute right-0 z-10 mt-2 w-56 rounded-lg border border-rule bg-panel p-3 font-sans text-xs text-ink/70 shadow-lg"
        >
          <div className="flex items-start justify-between gap-2">
            <div>
              <p>{qualityDetail[quality]}</p>
              <p className="mt-1 text-ink/70">Updated 2s ago</p>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close"
              className="flex-none touch-manipulation rounded text-ink/50 transition-colors hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-panel"
            >
              <CloseIcon />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
