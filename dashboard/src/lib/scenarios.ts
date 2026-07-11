/**
 * Shared types and small constants for the dashboard's live data — real
 * shapes from /docs/api-contract.md, no mock data (see #46).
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
