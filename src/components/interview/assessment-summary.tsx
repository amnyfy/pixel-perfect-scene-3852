import {
  CheckCircle2,
  Target,
  MessageSquare,
  BookOpen,
} from "lucide-react";

interface AssessmentSummaryProps {
  strengths: string[];
  improvements: string[];
  notAssessed: string[];
  questionsAnswered: number;
  totalQuestions: number;
}

export function AssessmentSummary({
  strengths,
  improvements,
  notAssessed,
  questionsAnswered,
  totalQuestions,
}: AssessmentSummaryProps) {
  const metrics = [
    {
      label: "Identified strengths",
      value: strengths.length,
      icon: CheckCircle2,
      color: "text-emerald-500",
    },
    {
      label: "Improvement suggestions",
      value: improvements.length,
      icon: Target,
      color: "text-amber-500",
    },
    {
      label: "Questions answered",
      value: `${questionsAnswered}/${totalQuestions}`,
      icon: MessageSquare,
      color: "text-blue-500",
    },
    {
      label: "Skills not assessed",
      value: notAssessed.length,
      icon: BookOpen,
      color: "text-muted-foreground",
    },
  ];

  return (
    <section className="space-y-4 rounded-xl border border-border bg-card p-5">
      <div>
        <h2 className="text-lg font-semibold">
          Assessment summary
        </h2>
        <p className="text-sm text-muted-foreground">
          Overview of your completed practice interview.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {metrics.map((metric) => (
          <div
            key={metric.label}
            className="min-w-0 rounded-lg border border-border bg-muted/30 p-4"
          >
            <metric.icon
              className={`mb-3 h-5 w-5 ${metric.color}`}
            />

            <p className="text-2xl font-bold tabular-nums">
              {metric.value}
            </p>

            <p className="text-xs text-muted-foreground">
              {metric.label}
            </p>
          </div>
        ))}
      </div>

      <div className="space-y-2 rounded-lg bg-muted/40 p-4">
        <h3 className="font-medium">
          Recommended next step
        </h3>

        <p className="text-sm text-muted-foreground">
          {improvements.length > 0
            ? "Review your improvement suggestions, practice the identified topics and attempt another interview."
            : "Continue practicing and explore additional role-specific interview questions."}
        </p>

        {strengths.length === 0 && (
          <p className="text-xs text-muted-foreground">
            No evidence-supported strengths were recorded.
            This does not establish an absence of ability.
          </p>
        )}

        {notAssessed.length > 0 && (
          <p className="text-xs text-muted-foreground">
            Skills not assessed should not be interpreted
            as weaknesses.
          </p>
        )}
      </div>
    </section>
  );
}
