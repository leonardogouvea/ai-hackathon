/**
 * Mock data shaped after /docs/api-contract.md so swapping to the real API
 * later is a drop-in: replace `scenarios[key]` with a fetch of /status +
 * /alerts (+ the /events stream for the waveform), same field names.
 */

export type ActivityClass = "fall" | "lying" | "idle" | "transition" | "walking";
export type Decision = "IGNORE" | "OBSERVE" | "ALERT";
export type DecisionSource = "llm" | "guardrail";

export const activityLabel: Record<ActivityClass, string> = {
  fall: "Fall detected",
  lying: "Lying down",
  idle: "Resting",
  transition: "Moving",
  walking: "Walking",
};

export type TimelineEntry = {
  activity: ActivityClass;
};

export type Notification = {
  time: string;
  decision: Decision;
  decisionSource: DecisionSource;
  justification: string;
};

export type ScenarioKey = "idle" | "real_fall" | "false_positive";

export type ScenarioState = {
  currentActivity: ActivityClass;
  immobilityDurationSeconds: number | null;
  lastDecision: Decision;
  timeline: TimelineEntry[];
  notifications: Notification[];
  waveform: number[];
};

function wave(length: number, amplitude: number, spikeAt?: number, spikeHeight = 0): number[] {
  return Array.from({ length }, (_, i) => {
    const base = Math.sin(i / 3) * amplitude + Math.sin(i / 7) * (amplitude / 2);
    const spike =
      spikeAt !== undefined ? spikeHeight * Math.exp(-((i - spikeAt) ** 2) / 4) : 0;
    return base + spike;
  });
}

const baseNotifications: Notification[] = [
  {
    time: "14:31",
    decision: "OBSERVE",
    decisionSource: "llm",
    justification: "logging only",
  },
  {
    time: "14:28",
    decision: "IGNORE",
    decisionSource: "llm",
    justification: "no concern",
  },
];

export const scenarios: Record<ScenarioKey, ScenarioState> = {
  idle: {
    currentActivity: "idle",
    immobilityDurationSeconds: 42,
    lastDecision: "OBSERVE",
    timeline: [{ activity: "walking" }, { activity: "transition" }, { activity: "idle" }],
    notifications: baseNotifications,
    waveform: wave(40, 4),
  },
  real_fall: {
    currentActivity: "fall",
    immobilityDurationSeconds: 30,
    lastDecision: "ALERT",
    timeline: [{ activity: "walking" }, { activity: "transition" }, { activity: "fall" }],
    notifications: [
      {
        time: "14:32",
        decision: "ALERT",
        decisionSource: "guardrail",
        justification:
          "Guardrail: high-confidence fall with prolonged immobility — alerted independently of LLM reasoning.",
      },
      ...baseNotifications,
    ],
    waveform: wave(40, 3, 32, 40),
  },
  false_positive: {
    currentActivity: "transition",
    immobilityDurationSeconds: 4,
    lastDecision: "IGNORE",
    timeline: [{ activity: "walking" }, { activity: "transition" }, { activity: "transition" }],
    notifications: [
      {
        time: "14:33",
        decision: "IGNORE",
        decisionSource: "llm",
        justification: "Fast sit-down, low model confidence (48%) — no concern.",
      },
      ...baseNotifications,
    ],
    waveform: wave(40, 3, 20, 12),
  },
};
