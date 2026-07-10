type SignalWaveformProps = {
  samples: number[];
  tone?: "calm" | "alarm";
};

/** Mocked CSI amplitude line — a stand-in for the real /events csi_data stream. */
export function SignalWaveform({ samples, tone = "calm" }: SignalWaveformProps) {
  const width = 200;
  const height = 56;
  const max = Math.max(...samples);
  const min = Math.min(...samples);
  const range = max - min || 1;

  const points = samples
    .map((value, i) => {
      const x = (i / (samples.length - 1)) * width;
      const y = height - ((value - min) / range) * height;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const color = tone === "alarm" ? "var(--alarm)" : "var(--calm)";

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      preserveAspectRatio="none"
      className="h-full w-full"
      aria-hidden="true"
    >
      <polyline
        points={points}
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
