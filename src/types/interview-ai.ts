export type InterviewStatus = "scheduled" | "completed" | "cancelled" | "missed";
export type InterviewType = "Technical" | "HR" | "Behavioral" | "Mixed";
export type Difficulty = "Beginner" | "Intermediate" | "Advanced";

export interface User {
  id: string;
  name: string;
  email: string;
  education?: string;
  experienceLevel?: string;
  preferredRoles?: string[];
  technicalSkills?: string[];
  resumeName?: string;
}

export interface Interview {
  startedAt?: string | null;
  id: string;
  role: string;
  type: InterviewType;
  difficulty: Difficulty;
  duration: number;
  scheduledAt: string;
  status: InterviewStatus;
  score?: number;
  questionsAnswered?: number;
  topics?: string;
  resumeName?: string;
}

export interface InterviewMessage {
  id: string;
  speaker: "interviewer" | "candidate";
  text: string;
  createdAt: string;
}

export interface InterviewSession {
  id: string;
  interviewId: string;
  messages: InterviewMessage[];
}

export interface AssessmentReport {
  interviewId: string;
  overallScore: number;
  technicalKnowledge: number;
  correctness: number;
  problemSolving: number;
  communication: number;
  relevance: number;
  strengths: string[];
  improvements: string[];
  recommendations: string[];
}

export interface APIResponse<T> {
  data: T;
  message?: string;
}