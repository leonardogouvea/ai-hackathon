"use client";

import { useEffect, useRef, useState } from "react";
import type { ActivityClass } from "@/lib/scenarios";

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
  };
};

type StreamEvent = CsiDataEvent | PredictionEvent | { type: string };

function stddev(row: number[]): number {
  const mean = row.reduce((sum, value) => sum + value, 0) / row.length;
  const variance = row.reduce((sum, value) => sum + (value - mean) ** 2, 0) / row.length;
  return Math.sqrt(variance);
}

export function useCsiWaveform(): {
  samples: number[];
  activityClass: ActivityClass | null;
  sessionActive: boolean;
} {
  const [samples, setSamples] = useState<number[]>([]);
  const [activityClass, setActivityClass] = useState<ActivityClass | null>(null);
  const [sessionActive, setSessionActive] = useState(false);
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
          setActivityClass(null);
          setSessionActive(true);
        }
        samplesRef.current = [...samplesRef.current, ...data.map(stddev)];
        setSamples(samplesRef.current);
      } else if (payload.type === "prediction") {
        setActivityClass((payload as PredictionEvent).event.activity_class);
      } else if (payload.type === "done") {
        setSessionActive(false);
      }
    };

    return () => {
      source.close();
    };
  }, []);

  return { samples, activityClass, sessionActive };
}
