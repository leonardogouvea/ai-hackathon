"use client";

import { useEffect, useRef, useState } from "react";
import type { ActivityClass, Decision, DecisionSource, Notification, TimelineEntry } from "@/lib/scenarios";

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

type AlertEvent = {
  type: "alert";
  alert: {
    triggered_at: string;
    confidence: number;
    decision_source: DecisionSource;
    summary: string | null;
    justification: string;
  };
};

type StreamEvent = CsiDataEvent | PredictionEvent | ReasoningEvent | AlertEvent | { type: string };

type LiveStatus = {
  currentActivity: ActivityClass | null;
  immobilityDurationSeconds: number | null;
  lastDecision: Decision | null;
};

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

export function useLiveSession(): {
  samples: number[];
  activityClass: ActivityClass | null;
  sessionActive: boolean;
  timeline: TimelineEntry[];
  status: LiveStatus;
  notifications: Notification[];
} {
  const [samples, setSamples] = useState<number[]>([]);
  const [sessionActive, setSessionActive] = useState(false);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [status, setStatus] = useState<LiveStatus>(initialStatus);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const samplesRef = useRef<number[]>([]);
  const notificationIdRef = useRef(0);
  // The /status seed fetch and the SSE stream both write sessionActive with
  // no inherent ordering — the fetch is a slower round-trip and can resolve
  // after SSE has already reported the session ended, reviving a dead
  // session in the UI. Once SSE has spoken (a real csi_data-start or done
  // event), it's authoritative and the seed becomes a no-op.
  const hasSeenSessionEventRef = useRef(false);

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL;

    // A page reload while a replay is already running (single global backend
    // session) would otherwise show both demo buttons enabled, and clicking
    // one would hit a 409 — seed sessionActive from the current server state.
    fetch(`${apiUrl}/status`)
      .then((res) => (res.ok ? res.json() : null))
      .then((json: { stream_active?: boolean } | null) => {
        if (json?.stream_active && !hasSeenSessionEventRef.current) setSessionActive(true);
      })
      .catch(() => {});

    const source = new EventSource(`${apiUrl}/events`);

    // `time` mixes a client clock (reasoning has no server timestamp) and a
    // server clock (alert's triggered_at) at second granularity, so it can
    // collide across entries — never use it as a React key, only for display.
    const pushNotification = (entry: Omit<Notification, "id">) => {
      notificationIdRef.current += 1;
      setNotifications((current) =>
        [{ ...entry, id: String(notificationIdRef.current) }, ...current].slice(0, MAX_NOTIFICATIONS),
      );
    };

    source.onmessage = (message) => {
      const payload = JSON.parse(message.data) as StreamEvent;

      if (payload.type === "csi_data") {
        const { timestep_start, data } = payload as CsiDataEvent;
        if (timestep_start === 0) {
          hasSeenSessionEventRef.current = true;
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
        pushNotification({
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
        const { triggered_at, confidence, decision_source, justification, summary } = (payload as AlertEvent).alert;
        setStatus((current) => ({ ...current, lastDecision: "ALERT" }));
        pushNotification({
          time: formatTime(triggered_at),
          decision: "ALERT",
          decisionSource: decision_source,
          confidence,
          justification,
          summary: summary || null,
        });
      } else if (payload.type === "done") {
        // Session ended — hand control back to the demo buttons' mock state
        // rather than freezing the hero card on the last live snapshot.
        hasSeenSessionEventRef.current = true;
        setSessionActive(false);
        setTimeline([]);
        setStatus(initialStatus);
        setNotifications([]);
      }
    };

    return () => {
      source.close();
    };
  }, []);

  return { samples, activityClass: status.currentActivity, sessionActive, timeline, status, notifications };
}
