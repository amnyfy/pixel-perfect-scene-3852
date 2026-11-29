interface AssessmentScoreProps {
  score: number;
}

export function AssessmentScore({
  score,
}: AssessmentScoreProps) {
  if (!Number.isFinite(score) || score < 0 || score > 100) {
    return (
      <div className="rounded-xl border p-5">
        Assessment score unavailable.
      </div>
    );
  }

  const value = Math.round(score);
  const radius = 62;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - value / 100);

  const performance =
    value >= 80
      ? {
          label: "Strong performance",
          color: "#16a34a",
        }
      : value >= 60
        ? {
            label: "Good performance",
            color: "#2563eb",
          }
        : value >= 40
          ? {
              label: "Developing skills",
              color: "#d97706",
            }
          : {
              label: "Needs more practice",
              color: "#dc2626",
            };

  return (
    <section className="rounded-xl border border-border bg-card p-5">
      <div className="flex flex-col items-center gap-5 sm:flex-row">
        <div className="relative h-40 w-40 shrink-0">
          <svg
            viewBox="0 0 150 150"
            className="h-full w-full"
            role="img"
            aria-label={`Assessment score ${value} out of 100`}
          >
            <circle
              cx="75"
              cy="75"
              r={radius}
              fill="none"
              stroke="currentColor"
              strokeWidth="11"
              opacity="0.1"
            />
            <circle
              cx="75"
              cy="75"
              r={radius}
              fill="none"
              stroke={performance.color}
              strokeWidth="11"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              transform="rotate(-90 75 75)"
              opacity={value === 0 ? 0 : 1}
            />
          </svg>

          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-4xl font-bold tabular-nums">
              {value}
            </span>
            <span className="text-sm text-muted-foreground">
              out of 100
            </span>
          </div>
        </div>

        <div className="space-y-2 text-center sm:text-left">
          <p className="text-sm text-muted-foreground">
            Overall assessment
          </p>

          <h3 className="text-xl font-semibold">
            {performance.label}
          </h3>

          <p className="text-sm text-muted-foreground">
            Review your strengths and improvement areas
            to prepare for your next interview.
          </p>

          <p className="text-xs text-muted-foreground">
            AI-generated practice assessment.
            Not a hiring decision.
          </p>
        </div>
      </div>
    </section>
  );
}
