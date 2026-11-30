export type ObservationSource =
  | "browser"
  | "heartbeat"
  | "server_timing"
  | "unknown";

export function observationSource(
  eventType: string
): ObservationSource {
  if (eventType.startsWith("browser_"))
    return "browser";

  if (eventType === "heartbeat_interrupted")
    return "server_timing";

  if ([
    "tab_hidden",
    "window_blur",
    "fullscreen_exit",
    "camera_not_ready",
    "security_restored",
  ].includes(eventType))
    return "heartbeat";

  return "unknown";
}

export const sourceLabels:
  Record<ObservationSource, string> = {
    browser: "Browser-reported observation",
    heartbeat: "Heartbeat observation",
    server_timing: "Server timing observation",
    unknown: "Unclassified observation",
  };

const eventLabels: Record<string, string> = {
  tab_hidden: "Interview tab hidden",
  window_blur: "Interview window lost focus",
  fullscreen_exit: "Fullscreen exited",
  camera_not_ready: "Camera requirement interrupted",
  security_restored: "Security environment restored",
  heartbeat_interrupted: "Heartbeat interruption detected",
};

export function integrityEventLabel(
  eventType: string
): string {
  const normalized = eventType.replace(
    /^browser_/, ""
  );

  return eventLabels[normalized]
    ?? normalized.replaceAll("_", " ");
}

export function summarizeIntegrity(
  counts: Record<string, number>
) {
  const result = {
    browserObservations: 0,
    heartbeatTransitions: 0,
    connectionInterruptions: 0,
    securityRestorations: 0,
    otherObservations: 0,
    totalObservations: 0,
  };

  for (const [type, count] of Object.entries(counts)) {
    if (!Number.isSafeInteger(count) || count < 0)
      continue;

    result.totalObservations += count;

    if (type === "security_restored") {
      result.securityRestorations += count;
      continue;
    }

    switch (observationSource(type)) {
      case "browser":
        result.browserObservations += count;
        break;

      case "heartbeat":
        result.heartbeatTransitions += count;
        break;

      case "server_timing":
        result.connectionInterruptions += count;
        break;

      default:
        result.otherObservations += count;
    }
  }

  return result;
}
