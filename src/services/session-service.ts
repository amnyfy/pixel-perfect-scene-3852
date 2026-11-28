import { authenticatedRequest } from "@/services/authenticated-api";

import type {
  JDAnalysis,
  InterviewReport,
} from "@/services/local-ai";

export interface SavedMessage {
  id: string;
  speaker: "interviewer" | "candidate";
  text: string;
  sequenceNumber: number;
  createdAt: string;
}

export interface InterviewSession {
  interviewId: string;
  status: string;
  jd: string | null;
  analysis: JDAnalysis | null;
  startedAt: string | null;
  messages: SavedMessage[];
  questionsAnswered: number;
  totalQuestions: number;
  report: InterviewReport | null;
}

function path(id: string) {
  return `/interviews/${encodeURIComponent(id)}`;
}

function notifyUpdate() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(
      new Event("interviewai:update")
    );
  }
}

export const sessionService = {
  async prepare(id: string, jd: string) {
    return authenticatedRequest<InterviewSession>(
      `${path(id)}/prepare`,
      {
        method: "PUT",
        body: JSON.stringify({ jd }),
        signal: AbortSignal.timeout(360000),
      }
    );
  },

  async get(id: string) {
    return authenticatedRequest<InterviewSession>(
      `${path(id)}/session`
    );
  },

  async start(id: string) {
    return authenticatedRequest<InterviewSession>(
      `${path(id)}/start`,
      {
        method: "POST",
        signal: AbortSignal.timeout(360000),
      }
    );
  },

  async answer(
    id: string,
    questionId: string,
    answer: string
  ) {
    const session =
      await authenticatedRequest<InterviewSession>(
        `${path(id)}/answer`,
        {
          method: "POST",
          body: JSON.stringify({
            question_id: questionId,
            answer,
          }),
          signal: AbortSignal.timeout(360000),
        }
      );

    notifyUpdate();

    return session;
  },

  async complete(id: string) {
    const session =
      await authenticatedRequest<InterviewSession>(
        `${path(id)}/complete`,
        {
          method: "POST",
          signal: AbortSignal.timeout(360000),
        }
      );

    notifyUpdate();

    return session;
  },

  async getReport(id: string) {
    return authenticatedRequest<InterviewReport>(
      `${path(id)}/report`
    );
  },
};
