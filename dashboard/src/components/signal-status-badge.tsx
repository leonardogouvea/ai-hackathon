"use client";

import { useEffect, useRef, useState } from "react";
import { CloseIcon } from "@/components/close-icon";
import { SignalMark } from "@/components/signal-mark";
import type { ConnectionStatus } from "@/lib/use-live-session";

const connectionLabel: Record<ConnectionStatus, string> = {
  connected: "Connected",
  connecting: "Connect",
};

const connectionTone: Record<ConnectionStatus, string> = {
  connected: "bg-calm/15 text-calm-strong",
  connecting: "bg-watch/15 text-watch-strong",
};

const connectionHover: Record<ConnectionStatus, string> = {
  connected: "hover:bg-calm/25",
  connecting: "hover:bg-watch/25",
};

const connectionDetail: Record<ConnectionStatus, string> = {
  connected: "Receiving live updates from the backend.",
  connecting: "Reconnecting to the sensor stream…",
};

const connectionMarkState: Record<ConnectionStatus, "idle" | "watch"> = {
  connected: "idle",
  connecting: "watch",
};

/**
 * Connection status to the backend's event stream — distinct from the
 * elderly-status card, which is where the actual live CSI signal lives
 * (it's data about her, not the system).
 */
export function SignalStatusBadge({
  connectionStatus = "connecting",
}: {
  connectionStatus?: ConnectionStatus;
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
        className={`flex touch-manipulation cursor-pointer items-center gap-2 rounded-full px-3 py-1.5 font-sans text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-cream ${connectionTone[connectionStatus]} ${connectionHover[connectionStatus]}`}
      >
        <SignalMark state={connectionMarkState[connectionStatus]} size={14} decorative />
        Signal: {connectionLabel[connectionStatus]}
      </button>

      <div
        id="signal-status-detail"
        hidden={!open}
        role="group"
        aria-labelledby="signal-status-title"
        className="absolute right-0 z-10 mt-2 w-56 rounded-lg border border-rule bg-panel font-sans text-xs text-ink/70 shadow-lg"
      >
        <div className="flex items-center justify-between gap-2 border-b border-rule px-3 py-2">
          <p id="signal-status-title" className="font-medium text-ink">
            Signal status
          </p>
          <button
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Close"
            className="flex-none touch-manipulation rounded text-ink/50 transition-colors hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink focus-visible:ring-offset-2 focus-visible:ring-offset-panel"
          >
            <CloseIcon />
          </button>
        </div>
        <div className="p-3">
          <p>{connectionDetail[connectionStatus]}</p>
        </div>
      </div>
    </div>
  );
}
