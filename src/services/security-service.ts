import { authenticatedRequest } from "@/services/authenticated-api";

export interface SecuritySnapshot {
  fullscreen: boolean;
  visible: boolean;
  focused: boolean;
  camera_ready: boolean;
}

export interface HeartbeatResponse {
  ready: boolean;
  heartbeat_received: boolean;
}

export interface BrowserSecurityEvent {
  event_id: string;
  event_type:
    | "tab_hidden"
    | "window_blur"
    | "fullscreen_exit";
}

export interface SecurityEventResponse {
  accepted_event_ids: string[];
  inserted: number;
}

export const securityService = {
  sendEvents(
    interviewId: string,
    events: BrowserSecurityEvent[],
    signal?: AbortSignal
  ) {
    return authenticatedRequest<SecurityEventResponse>(
      `/interviews/${encodeURIComponent(interviewId)}/security/events`,
      {
        method: "POST",
        body: JSON.stringify({ events }),
        signal: signal ?? null,
      }
    );
  },

  heartbeat(
    interviewId: string,
    snapshot: SecuritySnapshot,
    signal?: AbortSignal
  ) {
    return authenticatedRequest<HeartbeatResponse>(
      `/interviews/${encodeURIComponent(interviewId)}/security/heartbeat`,
      {
        method: "POST",
        body: JSON.stringify(snapshot),
        signal: signal ?? null,
      }
    );
  },

  summary(interviewId: string) {
    return authenticatedRequest<{
      interview_id: string;
      events: Record<string, number>;
    }>(
      `/interviews/${encodeURIComponent(interviewId)}/security/summary`
    );
  },
};
