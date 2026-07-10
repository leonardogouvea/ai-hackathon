type SignalMarkProps = {
  state?: "idle" | "watch" | "alert";
  size?: number;
  className?: string;
  decorative?: boolean;
};

/**
 * The product's signature mark: concentric ripple arcs, the same physical
 * phenomenon the CSI model reads (radio waves bending around a body).
 * Idle: even, calm arcs. Watch: same shape in amber. Alert: a sharp spike
 * breaks the rhythm.
 *
 * Keep in sync with docs/assets/brand/logo-mark.svg (idle) and
 * logo-mark-alert.svg (alert) — those are hand-exported copies for use
 * outside the app (slides, cover image) and don't update automatically.
 */
export function SignalMark({
  state = "idle",
  size = 32,
  className,
  decorative = false,
}: SignalMarkProps) {
  const color =
    state === "alert" ? "var(--alarm)" : state === "watch" ? "var(--watch)" : "var(--calm)";
  const isAlert = state === "alert";

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      {...(decorative
        ? { "aria-hidden": true }
        : {
            role: "img",
            "aria-label": isAlert
              ? "WiFall Watch signal mark, alert state"
              : "WiFall Watch signal mark",
          })}
      className={className}
    >
      <circle cx="24" cy="24" r="3.5" fill={color} />
      <circle
        cx="24"
        cy="24"
        r="10"
        stroke={color}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray="14 8.8"
      />
      <circle
        cx="24"
        cy="24"
        r="17"
        stroke={color}
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray="20 13.7"
        opacity="0.6"
      />
      {isAlert ? (
        <path
          d="M24 1 L27 15 L24 10 L30 21"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      ) : (
        <circle
          cx="24"
          cy="24"
          r="23"
          stroke={color}
          strokeWidth="2"
          strokeLinecap="round"
          strokeDasharray="24 20.6"
          opacity="0.3"
        />
      )}
    </svg>
  );
}
