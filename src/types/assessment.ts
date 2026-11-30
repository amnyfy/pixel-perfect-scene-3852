export type AssessmentQuality =
  | "unanswered"
  | "manipulation"
  | "irrelevant"
  | "incorrect"
  | "partial"
  | "correct"
  | "uncertain";

export interface AnswerAssessment {
  question: string;
  feedback: string;
  primary?: string | null;
  verification?: string | null;
  quality: AssessmentQuality;
  score_min: number | null;
  score_max: number | null;
}

export interface AssessmentDetails {
  assessment_model: string;
  provisional: boolean;
  total_questions: number;
  scored_questions: number;
  uncertain_questions: number;
  coverage_percent: number;
  score_min: number | null;
  score_max: number | null;
  status: "complete" | "incomplete";
  answers: AnswerAssessment[];
}
