/**
 * Mock data shaped after /docs/api-contract.md so swapping to the real API
 * later is a drop-in: replace `scenarios[key]` with a fetch of /status +
 * /alerts, same field names.
 */

export type ActivityClass = "fall" | "lying" | "idle" | "transition" | "walking";
export type Decision = "IGNORE" | "OBSERVE" | "ALERT";
export type DecisionSource = "llm" | "guardrail" | "manual";

// Single hardcoded demo subject — no profile management UI exists yet.
// Shared by the page's display text and the real POST /stream/start body.
export const DEMO_ELDERLY_PROFILE = {
  name: "Maria",
  age: 82,
  mobility_level: "low" as const,
};

export const activityLabel: Record<ActivityClass, string> = {
  fall: "Fall detected",
  lying: "Lying down",
  idle: "Resting",
  transition: "Moving",
  walking: "Walking",
};

export type TimelineEntry = {
  activity: ActivityClass;
  timestamp: string;
};

export type Notification = {
  // Stable React list key. `time` alone isn't unique — it mixes a client
  // clock and a server clock at second granularity and can collide.
  id: string;
  time: string;
  decision: Decision;
  decisionSource: DecisionSource;
  confidence: number;
  justification: string;
  summary: string | null;
};

export type ScenarioKey = "idle" | "real_fall" | "false_positive";

export type ScenarioState = {
  currentActivity: ActivityClass;
  immobilityDurationSeconds: number | null;
  lastDecision: Decision;
  timeline: TimelineEntry[];
  notifications: Notification[];
};

const baseNotifications: Notification[] = [
  {
    id: "mock-observe-1431",
    time: "14:31",
    decision: "OBSERVE",
    decisionSource: "llm",
    confidence: 0.7,
    justification: "logging only",
    summary: "Resident paused briefly — no signs of distress.",
  },
  {
    id: "mock-ignore-1428",
    time: "14:28",
    decision: "IGNORE",
    decisionSource: "llm",
    confidence: 0.85,
    justification: "no concern",
    summary: "Normal activity.",
  },
];

export const scenarios: Record<ScenarioKey, ScenarioState> = {
  idle: {
    currentActivity: "idle",
    immobilityDurationSeconds: 42,
    lastDecision: "OBSERVE",
    timeline: [
      { activity: "walking", timestamp: "14:30:00" },
      { activity: "transition", timestamp: "14:31:15" },
      { activity: "idle", timestamp: "14:31:40" },
    ],
    notifications: baseNotifications,
  },
  real_fall: {
    currentActivity: "fall",
    immobilityDurationSeconds: 30,
    lastDecision: "ALERT",
    timeline: [
      { activity: "walking", timestamp: "14:30:00" },
      { activity: "transition", timestamp: "14:31:50" },
      { activity: "fall", timestamp: "14:32:10" },
    ],
    notifications: [
      {
        id: "mock-alert-1432",
        time: "14:32",
        decision: "ALERT",
        decisionSource: "guardrail",
        confidence: 0.92,
        justification:
          "Guardrail: high-confidence fall with prolonged immobility — alerted independently of LLM reasoning.",
        summary: "Fall with 30s of immobility — emergency alert triggered.",
      },
      ...baseNotifications,
    ],
  },
  false_positive: {
    currentActivity: "transition",
    immobilityDurationSeconds: 4,
    lastDecision: "IGNORE",
    timeline: [
      { activity: "walking", timestamp: "14:33:00" },
      { activity: "transition", timestamp: "14:33:20" },
      { activity: "transition", timestamp: "14:33:22" },
    ],
    notifications: [
      {
        id: "mock-ignore-1433",
        time: "14:33",
        decision: "IGNORE",
        decisionSource: "llm",
        confidence: 0.48,
        justification: "Fast sit-down, low model confidence (48%) — no concern.",
        summary: "Brief transition, likely a sit-down — not a fall.",
      },
      ...baseNotifications,
    ],
  },
};
