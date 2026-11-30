import {
  ClipboardCheck,
  AlertCircle,
} from "lucide-react";

import type {
  AssessmentDetails,
} from "@/types/assessment";

import {
  assessmentDisplay,
  formatScoreRange,
} from "@/lib/assessment-display";

interface Props {
  details: AssessmentDetails;
  questions: string[];
}

const qualityLabels: Record<string, string> = {
  unanswered: "Unanswered",
  manipulation: "Invalid assessment response",
  irrelevant: "Off-topic response",
  incorrect: "Incorrect response",
  partial: "Partially correct",
  correct: "Adequate response",
  uncertain: "Evaluation uncertain",
};

export function AssessmentDetailsPanel({
  details,
  questions,
}: Props) {
  const display = assessmentDisplay(null, details);

  const coverage = Number.isFinite(
    details.coverage_percent
  )
    ? Math.max(
        0,
        Math.min(100, details.coverage_percent)
      )
    : 0;

  return (
    <section className="space-y-5 rounded-xl border border-border bg-card p-5">

      <div className="flex items-center gap-3">
        <ClipboardCheck className="size-6 text-primary" />

        <div>
          <h2 className="text-lg font-semibold">
            Detailed AI assessment
          </h2>

          <p className="text-xs text-muted-foreground">
            Provisional practice evaluation
          </p>
        </div>
      </div>

      <div className="rounded-lg border bg-muted/30 p-4">

        <p className="text-sm text-muted-foreground">
          {display.label}
        </p>

        <p className="mt-2 break-words text-3xl font-bold">
          {display.value}
        </p>

        <p className="mt-2 text-sm text-muted-foreground">
          {display.description}
        </p>

      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">

        <div className="rounded-lg border p-3">
          <p className="text-xs text-muted-foreground">
            Evaluated responses
          </p>

          <p className="mt-2 text-xl font-semibold">
            {details.scored_questions}/{details.total_questions}
          </p>
        </div>

        <div className="rounded-lg border p-3">
          <p className="text-xs text-muted-foreground">
            Uncertain responses
          </p>

          <p className="mt-2 text-xl font-semibold">
            {details.uncertain_questions}
          </p>
        </div>

        <div className="rounded-lg border p-3">
          <p className="text-xs text-muted-foreground">
            Assessment coverage
          </p>

          <p className="mt-2 text-xl font-semibold">
            {coverage}%
          </p>
        </div>

      </div>

      <div
        role="progressbar"
        aria-label="Assessment coverage"
        aria-valuenow={coverage}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 overflow-hidden rounded-full bg-muted"
      >
        <div
          className="h-full rounded-full bg-primary"
          style={{ width: `${coverage}%` }}
        />
      </div>

      {details.status !== "complete" && (
        <div className="flex items-start gap-3 rounded-lg border p-4">
          <AlertCircle className="mt-0.5 size-5 shrink-0 text-amber-500" />

          <p className="text-sm">
            Some responses could not be evaluated reliably.
            Uncertain responses are not automatically
            treated as incorrect or assigned zero marks.
          </p>
        </div>
      )}

      <div className="space-y-3">

        <h3 className="font-semibold">
          Question-wise evaluation
        </h3>

        {details.answers.map((answer, index) => {

          const range =
            answer.quality === "uncertain"
              ? null
              : formatScoreRange(
                  answer.score_min,
                  answer.score_max
                );

          return (
            <article
              key={index}
              className="space-y-3 rounded-lg border p-4"
            >
              <p className="text-xs font-medium text-muted-foreground">
                Question {index + 1}
              </p>

              <p className="break-words text-sm font-medium">
                {answer.question ||
                  questions[index] ||
                  "Interview question"}
              </p>

              <div className="flex flex-wrap items-center justify-between gap-2">

                <span className="rounded-md border px-2 py-1 text-xs">
                  {qualityLabels[answer.quality]
                    ?? "Evaluation unavailable"}
                </span>

                <span className="text-sm font-semibold">
                  {range ?? "Score unavailable"}
                </span>

              </div>

              {answer.feedback && (
                <div className="rounded-md bg-muted/30 p-3">
                  <p className="text-xs font-medium">
                    AI practice feedback
                  </p>
                  <p className="mt-1 break-words text-sm text-muted-foreground">
                    {answer.feedback}
                  </p>
                </div>
              )}

            </article>
          );
        })}

      </div>

      <p className="text-xs text-muted-foreground">
        Assessment model: {details.assessment_model}.
        Classification and score ranges may contain errors.
        Coverage measures evaluated responses, not accuracy.
        This report is intended for interview practice only.
      </p>

    </section>
  );
}
