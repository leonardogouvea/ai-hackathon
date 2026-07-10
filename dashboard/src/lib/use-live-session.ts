"use client";

import { useEffect, useRef, useState } from "react";
import type { ActivityClass, Decision, TimelineEntry } from "@/lib/scenarios";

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
  };
};

type AlertEvent = {
  type: "alert";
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
} {
  const [samples, setSamples] = useState<number[]>([]);
  const [sessionActive, setSessionActive] = useState(false);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [status, setStatus] = useState<LiveStatus>(initialStatus);
  const samplesRef = useRef<number[]>([]);

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL;
    const source = new EventSource(`${apiUrl}/events`);

    source.onmessage = (message) => {
      const payload = JSON.parse(message.data) as StreamEvent;

      if (payload.type === "csi_data") {
        const { timestep_start, data } = payload as CsiDataEvent;
        if (timestep_start === 0) {
          samplesRef.current = [];
          setSessionActive(true);
          setTimeline([]);
          setStatus(initialStatus);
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
        const { decision } = (payload as ReasoningEvent).decision;
        setStatus((current) => ({ ...current, lastDecision: decision }));
      } else if (payload.type === "alert") {
        setStatus((current) => ({ ...current, lastDecision: "ALERT" }));
      } else if (payload.type === "done") {
        // Session ended — hand control back to the demo buttons' mock state
        // rather than freezing the hero card on the last live snapshot, since
        // #45 hasn't wired those buttons to trigger a real replay yet.
        setSessionActive(false);
        setTimeline([]);
        setStatus(initialStatus);
      }
    };

    return () => {
      source.close();
    };
  }, []);

  return { samples, activityClass: status.currentActivity, sessionActive, timeline, status };
}
