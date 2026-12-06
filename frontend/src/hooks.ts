import { useEffect, useRef, useState } from "react";
import { eventsUrl } from "./api";
import type { RunEvent } from "./types";

/** Subscribes to a run's SSE stream and forwards every event. */
export function useRunStream(runId: string | null, onEvent: (event: RunEvent) => void): void {
  const handler = useRef(onEvent);
  handler.current = onEvent;

  useEffect(() => {
    if (!runId) return;
    const source = new EventSource(eventsUrl(runId));
    source.onmessage = (message) => {
      try {
        handler.current(JSON.parse(message.data) as RunEvent);
      } catch {
        // ignore malformed frames
      }
    };
    return () => source.close();
  }, [runId]);
}

/** Ticking clock used for elapsed-time displays. */
export function useNow(active: boolean, interval = 1000): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => setNow(Date.now()), interval);
    return () => window.clearInterval(timer);
  }, [active, interval]);
  return now;
}
