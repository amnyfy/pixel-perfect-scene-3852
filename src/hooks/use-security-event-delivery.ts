import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  securityService,
  type BrowserSecurityEvent,
} from "@/services/security-service";

type EventType = BrowserSecurityEvent["event_type"];

const MAX_PENDING = 500;
const BATCH_SIZE = 50;

export function useSecurityEventDelivery(
  interviewId: string,
  enabled: boolean
) {
  const pending = useRef<BrowserSecurityEvent[]>([]);
  const generation = useRef(0);
  const busy = useRef(false);
  const controllerRef =
    useRef<AbortController | null>(null);

  const [pendingCount, setPendingCount] = useState(0);
  const [error, setError] = useState("");
  const [overflow, setOverflow] = useState(false);

  const flush = useCallback(async (): Promise<boolean> => {
    if (!enabled) return false;

    if (busy.current) return false;

    if (!pending.current.length) return true;

    const current = generation.current;
    const batch = pending.current.slice(0, BATCH_SIZE);

    busy.current = true;

    const controller = new AbortController();
    controllerRef.current = controller;

    const timeout = window.setTimeout(
      () => controller.abort(),
      8000
    );

    try {
      const response = await securityService.sendEvents(
        interviewId,
        batch,
        controller.signal
      );

      if (current !== generation.current) return false;

      const accepted = new Set(
        response.accepted_event_ids
      );

      pending.current = pending.current.filter(
        event => !accepted.has(event.event_id)
      );

      setPendingCount(pending.current.length);

      if (!batch.every(
        event => accepted.has(event.event_id)
      )) {
        setError("Some security observations remain pending.");
        return false;
      }

      setError("");

      return pending.current.length === 0;

    } catch (err) {
      if (current === generation.current) {
        setError(
          err instanceof Error
            ? err.message
            : "Security event delivery unavailable."
        );
      }

      return false;

    } finally {
      window.clearTimeout(timeout);

      if (current === generation.current) {
        busy.current = false;
        controllerRef.current = null;
      }
    }
  }, [interviewId, enabled]);

  const record = useCallback((type: EventType) => {
    if (!enabled) return;

    if (pending.current.length >= MAX_PENDING) {
      setOverflow(true);
      return;
    }

    pending.current.push({
      event_id: crypto.randomUUID(),
      event_type: type,
    });

    setPendingCount(pending.current.length);

    void flush();
  }, [enabled, flush]);

  useEffect(() => {
    generation.current += 1;

    pending.current = [];
    busy.current = false;

    setPendingCount(0);
    setError("");
    setOverflow(false);

    if (!enabled) return;

    const retry = () => void flush();

    const interval = window.setInterval(retry, 3000);

    window.addEventListener("online", retry);
    window.addEventListener("focus", retry);

    return () => {
      generation.current += 1;

      window.clearInterval(interval);

      window.removeEventListener("online", retry);
      window.removeEventListener("focus", retry);

      controllerRef.current?.abort();
    };
  }, [interviewId, enabled, flush]);

  return {
    record,
    flush,
    pendingCount,
    error,
    overflow,
  };
}
