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

export const securityService = {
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
