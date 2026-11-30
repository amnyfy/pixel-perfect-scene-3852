import {
  authenticatedRequest,
} from "@/services/authenticated-api";

export interface IntegrityEvent {
  id: number;
  type: string;
  timestamp: string;
}

export interface IntegrityTimeline {
  interview_id: string;
  monitoring_observed: boolean;
  total_events: number;
  truncated: boolean;
  events: IntegrityEvent[];
}

export interface IntegritySummary {
  interview_id: string;
  events: Record<string, number>;
}

export const integrityService = {
  async get(interviewId: string, signal?: AbortSignal) {
    const base =
      `/interviews/${encodeURIComponent(interviewId)}/security`;

    const [summary, timeline] = await Promise.all([
      authenticatedRequest<IntegritySummary>(
        `${base}/summary`,
        { signal: signal ?? null }
      ),

      authenticatedRequest<IntegrityTimeline>(
        `${base}/timeline`,
        { signal: signal ?? null }
      ),
    ]);

    return { summary, timeline };
  },
};
