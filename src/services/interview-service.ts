import { authenticatedRequest } from "@/services/authenticated-api";
import type { Interview } from "@/types/interview-ai";

type InterviewCreate = Pick<
  Interview,
  "role" | "type" | "difficulty" | "duration" |
  "scheduledAt" | "topics" | "resumeName"
>;

function notifyUpdate() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event("interviewai:update"));
  }
}

function normalize(item: Interview): Interview {
  const { score, questionsAnswered, ...rest } = item;

  return {
    ...rest,
    ...(score != null ? { score } : {}),
    ...(questionsAnswered != null ? { questionsAnswered } : {}),
    topics: item.topics ?? "",
    resumeName: item.resumeName ?? "",
  };
}

export const interviewService = {
  async list(): Promise<Interview[]> {
    const items = await authenticatedRequest<Interview[]>(
      "/interviews"
    );
    return items.map(normalize);
  },

  async get(id: string): Promise<Interview> {
    const item = await authenticatedRequest<Interview>(
      `/interviews/${encodeURIComponent(id)}`
    );
    return normalize(item);
  },

  async create(data: InterviewCreate): Promise<Interview> {
    const item = await authenticatedRequest<Interview>(
      "/interviews",
      {
        method: "POST",
        body: JSON.stringify(data),
      }
    );

    notifyUpdate();
    return normalize(item);
  },

  async reschedule(
    id: string,
    scheduledAt: string
  ): Promise<Interview> {
    const item = await authenticatedRequest<Interview>(
      `/interviews/${encodeURIComponent(id)}/reschedule`,
      {
        method: "PATCH",
        body: JSON.stringify({ scheduledAt }),
      }
    );

    notifyUpdate();
    return normalize(item);
  },

  async cancel(id: string): Promise<Interview> {
    const item = await authenticatedRequest<Interview>(
      `/interviews/${encodeURIComponent(id)}/cancel`,
      { method: "PATCH" }
    );

    notifyUpdate();
    return normalize(item);
  },
};
