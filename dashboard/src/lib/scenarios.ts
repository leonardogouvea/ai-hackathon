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
    timeline: [{ activity: "walking" }, { activity: "transition" }, { activity: "idle" }],
    notifications: baseNotifications,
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
  },
};
