import type { AssessmentDetails } from "@/types/assessment";

export function isValidScore(
  score: unknown
): score is number {
  return (
    typeof score === "number" &&
    Number.isFinite(score) &&
    score >= 0 &&
    score <= 100
  );
}

export function formatScoreRange(
  minimum: unknown,
  maximum: unknown
): string | null {
  if (
    !isValidScore(minimum) ||
    !isValidScore(maximum) ||
    minimum > maximum
  ) {
    return null;
  }

  return `${minimum}–${maximum}/100`;
}

export function assessmentDisplay(
  score: number | null | undefined,
  details?: AssessmentDetails | null
) {
  if (details) {
    const range =
      details.status === "complete" &&
      details.total_questions > 0 &&
      details.scored_questions === details.total_questions &&
      details.uncertain_questions === 0
        ? formatScoreRange(
            details.score_min,
            details.score_max
          )
        : null;

    return {
      label: range
        ? "Provisional assessment range"
        : "Overall assessment unavailable",
      value: range ?? "Unavailable",
      description: range
        ? "All responses evaluated. This is a provisional range, not a validated score."
        : "An overall score has been withheld because the assessment is incomplete or uncertain.",
    };
  }

  if (isValidScore(score)) {
    return {
      label: "Legacy assessment score",
      value: `${score}/100`,
      description:
        "Previously saved AI practice score.",
    };
  }

  return {
    label: "Assessment score",
    value: "Unavailable",
    description:
      "No numerical assessment score is available.",
  };
}

export function formatSavedScore(
  score: unknown
): string {
  return isValidScore(score)
    ? `${score}/100`
    : "See report";
}
