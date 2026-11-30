import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  securityService,
  type SecuritySnapshot,
} from "@/services/security-service";

export function useSecurityHeartbeat(
  interviewId: string,
  enabled: boolean,
  snapshot: SecuritySnapshot
) {
  const latest = useRef(snapshot);
  latest.current = snapshot;

  const [connected, setConnected] = useState(false);
  const [serverReady, setServerReady] = useState(false);
  const [error, setError] = useState("");

  const queue = useRef<Promise<boolean>>(
    Promise.resolve(false)
  );

  const generation = useRef(0);
  const controllerRef = useRef<AbortController | null>(null);

  const send = useCallback((): Promise<boolean> => {
    const current = generation.current;

    const task = queue.current
      .catch(() => false)
      .then(async () => {
        if (!enabled || current !== generation.current) {
          return false;
        }

        const controller = new AbortController();
        controllerRef.current = controller;

        const timeout = window.setTimeout(
          () => controller.abort(),
          8000
        );

        const payload = { ...latest.current };

        try {
          const response = await securityService.heartbeat(
            interviewId,
            payload,
            controller.signal
          );

          if (current !== generation.current) {
            return false;
          }

          const ready =
            response.heartbeat_received === true &&
            response.ready === true &&
            Object.values(latest.current).every(Boolean);

          setConnected(response.heartbeat_received === true);
          setServerReady(ready);
          setError("");

          return ready;

        } catch (err) {
          if (current === generation.current) {
            setConnected(false);
            setServerReady(false);

            setError(
              err instanceof Error
                ? err.message
                : "Security connection unavailable."
            );
          }

          return false;

        } finally {
          window.clearTimeout(timeout);

          if (controllerRef.current === controller) {
            controllerRef.current = null;
          }
        }
      });

    queue.current = task;

    return task;
  }, [interviewId, enabled]);

  useEffect(() => {
    generation.current += 1;

    setConnected(false);
    setServerReady(false);
    setError("");

    if (!enabled) return;

    let pending = false;

    const tick = async () => {
      if (pending) return;

      pending = true;

      try {
        await send();
      } finally {
        pending = false;
      }
    };

    void tick();

    const interval = window.setInterval(
      () => void tick(),
      5000
    );

    const reconnect = () => void tick();

    window.addEventListener("online", reconnect);
    window.addEventListener("focus", reconnect);

    return () => {
      generation.current += 1;

      window.clearInterval(interval);

      window.removeEventListener(
        "online", reconnect
      );

      window.removeEventListener(
        "focus", reconnect
      );

      controllerRef.current?.abort();
    };
  }, [enabled, interviewId, send]);

  useEffect(() => {
    if (!enabled) return;

    setServerReady(false);

    const timer = window.setTimeout(
      () => void send(),
      150
    );

    return () => window.clearTimeout(timer);

  }, [
    enabled,
    snapshot.fullscreen,
    snapshot.visible,
    snapshot.focused,
    snapshot.camera_ready,
    send,
  ]);

  return {
    connected,
    serverReady: serverReady &&
      Object.values(snapshot).every(Boolean),
    error,
    send,
  };
}
