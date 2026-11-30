import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

export type SecurityEventType =
  | "tab_hidden"
  | "window_blur"
  | "fullscreen_exit";

export interface SecurityEvent {
  type: SecurityEventType;
  timestamp: string;
}

interface SecurityState {
  fullscreen: boolean;
  visible: boolean;
  focused: boolean;
}

type SafariDocument = Document & {
  webkitFullscreenElement?: Element | null;
};

type SafariElement = HTMLElement & {
  webkitRequestFullscreen?: () => void | Promise<void>;
};

function readState(): SecurityState {
  if (typeof document === "undefined") {
    return {
      fullscreen: false,
      visible: false,
      focused: false,
    };
  }

  const doc = document as SafariDocument;

  return {
    fullscreen: Boolean(
      doc.fullscreenElement ||
      doc.webkitFullscreenElement
    ),
    visible: document.visibilityState === "visible",
    focused: document.hasFocus(),
  };
}

export function useInterviewSecurity(
  enabled: boolean,
  monitoring: boolean,
  onEvent?: (type: SecurityEventType) => void
) {
  const [state, setState] =
    useState<SecurityState>(readState);

  const [events, setEvents] =
    useState<SecurityEvent[]>([]);

  const [error, setError] = useState("");

  const previous = useRef<SecurityState | null>(null);

  const record = useCallback(
    (type: SecurityEventType) => {
      onEvent?.(type);

      setEvents(current => [
        ...current,
        {
          type,
          timestamp: new Date().toISOString(),
        },
      ].slice(-500));
    },
    [onEvent]
  );

  useEffect(() => {
    if (!enabled) {
      previous.current = null;
      return;
    }

    previous.current = readState();
    setState(previous.current);

    function synchronize() {
      const next = readState();
      const old = previous.current;

      if (monitoring && old) {
        if (old.visible && !next.visible) {
          record("tab_hidden");
        }

        if (old.focused && !next.focused) {
          record("window_blur");
        }

        if (old.fullscreen && !next.fullscreen) {
          record("fullscreen_exit");
        }
      }

      previous.current = next;
      setState(next);
    }

    document.addEventListener(
      "visibilitychange",
      synchronize
    );

    document.addEventListener(
      "fullscreenchange",
      synchronize
    );

    document.addEventListener(
      "webkitfullscreenchange",
      synchronize
    );

    window.addEventListener("focus", synchronize);
    window.addEventListener("blur", synchronize);

    const interval = window.setInterval(
      synchronize,
      1000
    );

    return () => {
      document.removeEventListener(
        "visibilitychange",
        synchronize
      );

      document.removeEventListener(
        "fullscreenchange",
        synchronize
      );

      document.removeEventListener(
        "webkitfullscreenchange",
        synchronize
      );

      window.removeEventListener("focus", synchronize);
      window.removeEventListener("blur", synchronize);

      window.clearInterval(interval);
    };
  }, [enabled, monitoring, record]);

  const enterFullscreen = useCallback(async () => {
    setError("");

    try {
      const element =
        document.documentElement as SafariElement;

      if (!readState().fullscreen) {
        if (element.requestFullscreen) {
          await element.requestFullscreen();
        } else if (element.webkitRequestFullscreen) {
          await element.webkitRequestFullscreen();
        } else {
          throw new Error(
            "Fullscreen is unsupported. Use a supported desktop browser."
          );
        }
      }

      setState(readState());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to enter fullscreen."
      );
    }
  }, []);

  const ready =
    enabled &&
    state.fullscreen &&
    state.visible &&
    state.focused;

  const counts = {
    tabSwitches: events.filter(
      e => e.type === "tab_hidden"
    ).length,

    focusLosses: events.filter(
      e => e.type === "window_blur"
    ).length,

    fullscreenExits: events.filter(
      e => e.type === "fullscreen_exit"
    ).length,
  };

  return {
    ...state,
    ready,
    events,
    counts,
    error,
    enterFullscreen,
  };
}
