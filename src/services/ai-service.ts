const AI_BASE_URL =
  import.meta.env["VITE_AI_BASE_URL"] ||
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

export interface AIReport {
  score: number;
  strengths: string[];
  improvements: string[];
  not_assessed: string[];
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(
    `${AI_BASE_URL}${path}`,
    options
  );

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(
      `API error ${response.status}: ${detail}`
    );
  }

  return response.json() as Promise<T>;
}

function post<T>(path: string, data: unknown) {
  return request<T>(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });
}

export const aiService = {
  health() {
    return request<{
      backend: string;
      ollama: string;
      model: string;
      model_available: boolean;
    }>("/health");
  },

  extractJD(file: File) {
    const formData = new FormData();
    formData.append("file", file);

    return request<{ text: string }>("/jd/extract", {
      method: "POST",
      body: formData,
    });
  },

  analyzeJD(text: string) {
    return post<JDAnalysis>("/jd/analyze", { text });
  },

  generateQuestion(
    jd: string,
    history: InterviewTurn[] = []
  ) {
    return post<{ question: string }>(
      "/interview/question",
      { jd, history }
    );
  },

  generateReport(
    jd: string,
    history: InterviewTurn[]
  ) {
    return post<AIReport>(
      "/interview/report",
      { jd, history }
    );
  },
};
