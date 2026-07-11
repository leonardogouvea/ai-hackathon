"use client";

import { useEffect, useRef, useState } from "react";
import type { ActivityClass, Decision, DecisionSource, Notification, TimelineEntry } from "@/lib/scenarios";

export type ConnectionStatus = "connecting" | "connected";

type CsiDataEvent = {
  type: "csi_data";
  timestep_start: number;
  data: number[][];
};

type PredictionEvent = {
  type: "prediction";
  event: {
    activity_class: ActivityClass;
    confidence: number;
    immobility_duration_seconds: number | null;
    timestamp: string;
  };
};

type ReasoningEvent = {
  type: "reasoning";
  decision: {
    decision: Decision;
    confidence: number;
    justification: string;
    summary: string | null;
  };
};

type AlertPayload = {
  triggered_at: string;
  confidence: number;
  decision_source: DecisionSource;
  summary: string | null;
  justification: string;
};

type AlertEvent = {
  type: "alert";
  alert: AlertPayload;
};

type StreamEvent = CsiDataEvent | PredictionEvent | ReasoningEvent | AlertEvent | { type: string };

type LiveStatus = {
  currentActivity: ActivityClass | null;
  immobilityDurationSeconds: number | null;
  lastDecision: Decision | null;
};

type StatusResponse = {
  stream_active?: boolean;
  current_activity?: string;
  immobility_duration_seconds?: number | null;
  last_decision?: Decision | null;
};

type AlertsResponse = {
  alerts?: AlertPayload[];
};

const VALID_ACTIVITY_CLASSES: ActivityClass[] = ["fall", "lying", "idle", "transition", "walking"];

const initialStatus: LiveStatus = {
  currentActivity: null,
  immobilityDurationSeconds: null,
  lastDecision: null,
};

const MAX_TIMELINE_ENTRIES = 5;
const MAX_NOTIFICATIONS = 5;

function stddev(row: number[]): number {
  const mean = row.reduce((sum, value) => sum + value, 0) / row.length;
  const variance = row.reduce((sum, value) => sum + (value - mean) ** 2, 0) / row.length;
  return Math.sqrt(variance);
}

function formatTime(isoTimestamp: string): string {
  return new Date(isoTimestamp).toLocaleTimeString("en-US", { hour12: false });
}

function fetchJson<T>(url: string): Promise<T | null> {
  return fetch(url)
    .then((res) => (res.ok ? res.json() : null))
    .catch((err) => {
      console.error(`Failed to fetch ${url}:`, err);
      return null;
    });
}

// The backend defaults current_activity to "unknown" before any session has
// ever run — not a real ActivityClass, so it maps to "nothing yet" like the
// rest of the app already treats a null status.
function toActivityClass(value: string | undefined): ActivityClass | null {
  return VALID_ACTIVITY_CLASSES.includes(value as ActivityClass) ? (value as ActivityClass) : null;
}

let notificationIdCounter = 0;

function alertToNotification(alert: AlertPayload): Notification {
  notificationIdCounter += 1;
  return {
    id: String(notificationIdCounter),
    time: formatTime(alert.triggered_at),
    decision: "ALERT",
    decisionSource: alert.decision_source,
    confidence: alert.confidence,
    justification: alert.justification,
    summary: alert.summary || null,
  };
}

export function useLiveSession(): {
  samples: number[];
  activityClass: ActivityClass | null;
  sessionActive: boolean;
  connectionStatus: ConnectionStatus;
  timeline: TimelineEntry[];
  status: LiveStatus;
  notifications: Notification[];
} {
  const [samples, setSamples] = useState<number[]>([]);
  const [sessionActive, setSessionActive] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionStatus>("connecting");
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [status, setStatus] = useState<LiveStatus>(initialStatus);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const samplesRef = useRef<number[]>([]);
  // REST hydration (mount, and again after `done`) races the SSE stream with
  // no inherent ordering — a slow fetch can resolve after a newer session has
  // already started or ended. Each hydrateFromRest() call captures the
  // current epoch; any session-boundary SSE event bumps it, so a resolving
  // fetch whose captured epoch no longer matches is stale and discarded. A
  // plain "has SSE spoken" boolean can't do this across repeated cycles: it
  // has no memory of which specific call it was guarding.
  const epochRef = useRef(0);

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL;

    // Hydrates idle-state data from REST — called on mount, and again after
    // a session ends (`done`) so the decision log picks up the alert that
    // session may have just persisted, instead of going stale until reload.
    // A page reload while a replay is already running (single global backend
    // session) would otherwise show both demo buttons enabled, and clicking
    // one would hit a 409 — the /status half of this also seeds session
    // state from the current server state for that case.
    function hydrateFromRest() {
      const epoch = epochRef.current;

      fetchJson<StatusResponse>(`${apiUrl}/status`).then((json) => {
        if (!json || epoch !== epochRef.current) return;
        if (json.stream_active) setSessionActive(true);
        setStatus((current) => ({
          currentActivity: current.currentActivity ?? toActivityClass(json.current_activity),
          immobilityDurationSeconds: current.immobilityDurationSeconds ?? json.immobility_duration_seconds ?? null,
          lastDecision: current.lastDecision ?? json.last_decision ?? null,
        }));
      });

      // No endpoint returns historical reasoning (IGNORE/OBSERVE) decisions,
      // only persisted alerts — so this can only ever seed the alert
      // entries, not the full decision log. No alerts yet is a genuinely
      // empty log, not a gap.
      fetchJson<AlertsResponse>(`${apiUrl}/alerts?limit=${MAX_NOTIFICATIONS}`).then((json) => {
        if (!json?.alerts?.length || epoch !== epochRef.current) return;
        setNotifications((current) => (current.length > 0 ? current : json.alerts!.map(alertToNotification)));
      });
    }

    hydrateFromRest();

    const source = new EventSource(`${apiUrl}/events`);
    source.onopen = () => setConnectionStatus("connected");
    source.onerror = () => setConnectionStatus("connecting"); // native EventSource auto-reconnects

    // `time` mixes a client clock (reasoning has no server timestamp) and a
    // server clock (alert's triggered_at) at second granularity, so it can
    // collide across entries — never use it as a React key, only for display.
    const pushNotification = (entry: Notification) => {
      setNotifications((current) => [entry, ...current].slice(0, MAX_NOTIFICATIONS));
    };

    source.onmessage = (message) => {
      const payload = JSON.parse(message.data) as StreamEvent;

      if (payload.type === "csi_data") {
        const { timestep_start, data } = payload as CsiDataEvent;
        if (timestep_start === 0) {
          epochRef.current += 1;
          samplesRef.current = [];
          setSessionActive(true);
          setTimeline([]);
          setStatus(initialStatus);
          setNotifications([]);
        }
        samplesRef.current = [...samplesRef.current, ...data.map(stddev)];
        setSamples(samplesRef.current);
      } else if (payload.type === "prediction") {
        const { activity_class, immobility_duration_seconds, timestamp } = (payload as PredictionEvent).event;
        setStatus((current) => ({
          ...current,
          currentActivity: activity_class,
          immobilityDurationSeconds: immobility_duration_seconds,
        }));
        setTimeline((current) => {
          const last = current[current.length - 1];
          if (last && last.activity === activity_class) return current;
          return [...current, { activity: activity_class, timestamp: formatTime(timestamp) }].slice(
            -MAX_TIMELINE_ENTRIES,
          );
        });
      } else if (payload.type === "reasoning") {
        const { decision, confidence, justification, summary } = (payload as ReasoningEvent).decision;
        setStatus((current) => ({ ...current, lastDecision: decision }));
        notificationIdCounter += 1;
        pushNotification({
          id: String(notificationIdCounter),
          // ReasoningDecision has no server timestamp; client receipt time is
          // close enough for a live demo log.
          time: formatTime(new Date().toISOString()),
          decision,
          decisionSource: "llm",
          confidence,
          justification,
          summary: summary || null,
        });
      } else if (payload.type === "alert") {
        setStatus((current) => ({ ...current, lastDecision: "ALERT" }));
        pushNotification(alertToNotification((payload as AlertEvent).alert));
      } else if (payload.type === "done") {
        // Session ended — go back to the real idle state (no session data)
        // rather than freezing the hero card on the last live snapshot, then
        // bump the epoch (invalidating any stale in-flight hydration) and
        // re-fetch so the decision log doesn't go stale.
        epochRef.current += 1;
        setSessionActive(false);
        setTimeline([]);
        setStatus(initialStatus);
        setNotifications([]);
        hydrateFromRest();
      }
    };

    return () => {
      source.close();
    };
  }, []);

  return {
    samples,
    activityClass: status.currentActivity,
    sessionActive,
    connectionStatus,
    timeline,
    status,
    notifications,
  };
}
