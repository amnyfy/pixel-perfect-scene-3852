import type { AssessmentDetails } from "@/types/assessment";
import { getAccessToken } from "@/services/auth-service";
const API_URL =
  import.meta.env["VITE_AI_API_URL"] ||
  "http://127.0.0.1:8000";

export interface JDAnalysis {
  role: string;
  skills: string[];
  responsibilities: string[];
  experience: string;
}

export interface InterviewTurn {
  question: string;
  answer: string;
}

export interface InterviewReport {
  score: number | null;
  assessment_details?: AssessmentDetails | null;
  strengths: string[];
  improvements: string[];
  not_assessed: string[];
}

async function request<T>(
  path: string,
  body: FormData | object
): Promise<T> {
  const isForm = body instanceof FormData;

  const response = await authenticatedAIFetch(`${API_URL}${path}`, {
    method: "POST",
    ...(isForm
      ? {}
      : { headers: { "Content-Type": "application/json" } }),
    body: isForm ? body : JSON.stringify(body),
    signal: AbortSignal.timeout(190000),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : `Request failed (${response.status})`
    );
  }

  return response.json() as Promise<T>;
}

export const localAI = {
  extractJD(file: File) {
    const data = new FormData();
    data.append("file", file);

    return request<{ text: string }>("/jd/extract", data);
  },

  analyzeJD(text: string) {
    return request<JDAnalysis>("/jd/analyze", { text });
  },

  generateQuestion(jd: string, history: InterviewTurn[]) {
    return request<{ question: string }>(
      "/interview/question",
      { jd, history }
    );
  },

  generateReport(jd: string, history: InterviewTurn[]) {
    return request<InterviewReport>(
      "/interview/report",
      { jd, history }
    );
  },
};


async function authenticatedAIFetch(
  input: RequestInfo | URL,
  init: RequestInit = {}
): Promise<Response> {
  const token = getAccessToken();

  if (!token) {
    throw new Error("Please sign in to continue.");
  }

  const headers = new Headers(init.headers);

  headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(input, {
    ...init,
    headers,
  });

  if (response.status === 401) {
    throw new Error(
      "Your session has expired. Please sign in again."
    );
  }

  return response;
}
