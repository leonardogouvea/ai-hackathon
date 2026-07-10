/**
 * Mock data shaped after /docs/api-contract.md so swapping to the real API
 * later is a drop-in: replace `scenarios[key]` with a fetch of /status +
 * /alerts, same field names.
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
  timestamp: string;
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
};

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
        time: "14:32",
        decision: "ALERT",
        decisionSource: "guardrail",
        justification:
          "Guardrail: high-confidence fall with prolonged immobility — alerted independently of LLM reasoning.",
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
        time: "14:33",
        decision: "IGNORE",
        decisionSource: "llm",
        justification: "Fast sit-down, low model confidence (48%) — no concern.",
      },
      ...baseNotifications,
    ],
  },
};
