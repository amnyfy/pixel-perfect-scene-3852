import {
  CheckCircle2,
  Circle,
  CircleDot,
} from "lucide-react";

interface InterviewProgressProps {
  answered: number;
  total: number;
}

export function InterviewProgress({
  answered,
  total,
}: InterviewProgressProps) {
  const safeTotal = Math.max(1, total);
  const completed = Math.min(
    safeTotal,
    Math.max(0, answered)
  );

  const percentage = Math.round(
    (completed / safeTotal) * 100
  );

  return (
    <section
      className="rounded-xl border bg-card p-4 space-y-4"
      aria-label="Interview progress"
    >
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-semibold">
            Interview progress
          </p>

          <p className="text-xs text-muted-foreground">
            {completed} of {safeTotal} questions answered
          </p>
        </div>

        <span className="text-sm font-semibold text-primary">
          {percentage}%
        </span>
      </div>

      <div
        className="h-2 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-valuenow={completed}
        aria-valuemin={0}
        aria-valuemax={safeTotal}
        aria-label="Questions answered"
      >
        <div
          className="h-full rounded-full bg-primary transition-all duration-300"
          style={{ width: `${percentage}%` }}
        />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        {Array.from(
          { length: safeTotal },
          (_, index) => {
            const done = index < completed;
            const current = index === completed;

            return (
              <div
                key={index}
                className="flex items-center gap-1.5 text-xs"
                aria-label={
                  `Question ${index + 1}: ` +
                  (done
                    ? "Answered"
                    : current
                      ? "Current"
                      : "Pending")
                }
              >
                {done ? (
                  <CheckCircle2 className="h-4 w-4 text-green-600" />
                ) : current ? (
                  <CircleDot className="h-4 w-4 text-primary" />
                ) : (
                  <Circle className="h-4 w-4 text-muted-foreground" />
                )}

                <span>Q{index + 1}</span>
              </div>
            );
          }
        )}
      </div>
    </section>
  );
}
