import type { ActivityClass } from "@/lib/scenarios";

type SignalWaveformProps = {
  samples: number[];
  activityClass: ActivityClass | null;
};

const activityColor: Record<ActivityClass, string> = {
  fall: "var(--alarm)",
  lying: "var(--watch)",
  transition: "var(--watch)",
  idle: "var(--calm)",
  walking: "var(--calm)",
};

/** Live CSI amplitude line, fed by the real /events csi_data stream via useCsiWaveform. */
export function SignalWaveform({ samples, activityClass }: SignalWaveformProps) {
  const width = 200;
  const height = 56;
  const max = Math.max(...samples);
  const min = Math.min(...samples);
  const range = max - min || 1;

  const points = samples
    .map((value, i) => {
      const x = samples.length > 1 ? (i / (samples.length - 1)) * width : width / 2;
      const y = height - ((value - min) / range) * height;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const color = activityClass ? activityColor[activityClass] : "var(--ink)";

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
        strokeOpacity={activityClass ? 1 : 0.35}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
