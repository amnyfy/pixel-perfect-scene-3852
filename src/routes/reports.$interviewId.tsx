import { assessmentDisplay, isValidScore } from "@/lib/assessment-display";
import { AssessmentDetailsPanel } from "@/components/interview/assessment-details";
import { IntegrityReport } from "@/components/interview/integrity-report";
import { AssessmentSummary } from "@/components/interview/assessment-summary";
import { AssessmentScore } from "@/components/interview/assessment-score";
import { useEffect, useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";

import {
  Award,
  CheckCircle2,
  TrendingUp,
  BookOpen,
  Loader2,
  ArrowLeft,
  MessageSquare,
  Printer,
} from "lucide-react";

import { AppShell, PageTitle } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import {
  sessionService,
  type InterviewSession,
} from "@/services/session-service";

import { useAuth } from "@/contexts/auth-context";

export const Route = createFileRoute("/reports/$interviewId")({
  component: ReportPage,
});

function ReportPage() {
  const { interviewId } = Route.useParams();
  const { user, ready } = useAuth();

  const [session, setSession] =
    useState<InterviewSession | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;

    setSession(null);
    setError("");
    setLoading(true);

    if (!ready) return;

    if (!user) {
      setLoading(false);
      return;
    }

    sessionService.get(interviewId)
      .then((result) => {
        if (active) setSession(result);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load assessment."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [interviewId, user, ready, reload]);

  const report = session?.report;

  const display = assessmentDisplay(
    report?.score,
    report?.assessment_details
  );

  return (
    <AppShell title="Assessment report">
      <PageTitle
        title="Interview assessment"
        description="Review your interview performance and personalized AI feedback."
      />

      <div className="assessment-workspace">

        {report && (
          <header className="assessment-cover">
            <div className="assessment-cover-icon">
              <Award className="size-7" />
            </div>

            <div className="min-w-0">
              <p className="assessment-eyebrow">
                INTERVIEWAI / PERFORMANCE REVIEW
              </p>

              <h2 className="assessment-cover-title">
                Your interview assessment
              </h2>

              <p className="text-sm leading-relaxed text-muted-foreground">
                Review your saved responses, assessment feedback
                and opportunities for further practice.
              </p>

              <div className="assessment-cover-meta">
                <span>
                  {session?.questionsAnswered ?? 0} responses submitted
                </span>
                <span>AI-generated practice feedback</span>
              </div>
            </div>
          </header>
        )}


        <div className="flex flex-wrap justify-between gap-3 print:hidden">
          <Button variant="outline" asChild>
            <Link to="/dashboard">
              <ArrowLeft className="mr-2 size-4" />
              Dashboard
            </Link>
          </Button>

          {report && (
            <Button
              variant="outline"
              onClick={() => window.print()}
            >
              <Printer className="mr-2 size-4" />
              Print / Save PDF
            </Button>
          )}
        </div>

        {loading ? (
          <section className="flex items-center justify-center gap-3 border border-border p-10">
            <Loader2 className="size-5 animate-spin" />
            Loading saved assessment...
          </section>
        ) : error ? (
          <section className="space-y-4 border border-destructive/30 p-6">
            <p role="alert" className="text-destructive">
              {error}
            </p>

            <Button
              variant="outline"
              onClick={() => setReload((n) => n + 1)}
            >
              Try again
            </Button>
          </section>
        ) : !session ? (
          <section className="border border-border p-6">
            Interview unavailable.
          </section>
        ) : !report ? (
          <section className="assessment-section space-y-4">
            <h2 className="text-lg font-semibold">
              Assessment not available
            </h2>

            <p className="text-sm text-muted-foreground">
              {session.status === "scheduled"
                ? "Complete your interview to generate an assessment."
                : "No saved assessment exists for this interview."}
            </p>

            {session.status === "scheduled" && (
              <Button asChild>
                <Link
                  to="/interview/$interviewId"
                  params={{ interviewId }}
                >
                  Continue interview
                </Link>
              </Button>
            )}
          </section>
        ) : (
          <>
            <section className="space-y-6 border border-border bg-card p-6">

              <div className="flex items-center gap-3">
                <Award className="size-8 text-primary" />

                <div>
                  <h2 className="text-xl font-semibold">
                    {session.analysis?.role ?? "Interview assessment"}
                  </h2>

                  <p className="text-sm text-muted-foreground">
                    Saved AI assessment report
                  </p>
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-3">

                <div className="border border-border bg-muted/30 p-5">
                  <p className="text-sm text-muted-foreground">
                    {display.label}
                  </p>

                  <p className="mt-2 text-4xl font-bold text-primary">
                    {display.value}
                  </p>
                </div>

                <div className="border border-border bg-muted/30 p-5">
                  <p className="text-sm text-muted-foreground">
                    Questions answered
                  </p>

                  <p className="mt-2 text-4xl font-bold">
                    {session.questionsAnswered}/{session.totalQuestions}
                  </p>
                </div>

                <div className="border border-border bg-muted/30 p-5">
                  <p className="text-sm text-muted-foreground">
                    Interview status
                  </p>

                  <p className="mt-3 flex items-center gap-2 font-semibold capitalize">
                    <CheckCircle2 className="size-5 text-success" />
                    {session.status}
                  </p>
                </div>

              </div>

              {report.assessment_details ? (
                <AssessmentDetailsPanel
                  details={report.assessment_details}
                  questions={session.messages
                    .filter((message) =>
                      message.speaker === "interviewer"
                    )
                    .map((message) => message.text)}
                />
              ) : isValidScore(report.score) ? (
                <AssessmentScore score={report.score} />
              ) : (
                <p className="text-sm text-muted-foreground">
                  Assessment score unavailable.
                </p>
              )}

              <AssessmentSummary
                strengths={report.strengths}
                improvements={report.improvements}
                notAssessed={report.not_assessed}
                questionsAnswered={session.questionsAnswered}
                totalQuestions={session.totalQuestions}
              />

              <p className="text-xs text-muted-foreground">
                AI-generated practice feedback is provisional and may
                contain errors. Assessment ranges are not statistical
                confidence intervals. Missing or uncertain assessments
                must not be interpreted as zero scores. This report
                is not a validated hiring decision.
              </p>

            </section>

            {[
              {
                title: "Strengths",
                icon: CheckCircle2,
                items: report.strengths,
                color: "text-success",
              },
              {
                title: "Areas for improvement",
                icon: TrendingUp,
                items: report.improvements,
                color: "text-primary",
              },
              {
                title: "Skills not assessed",
                icon: BookOpen,
                items: report.not_assessed,
                color: "text-muted-foreground",
              },
            ].map((section) => (
              <section
                key={section.title}
                className="assessment-section space-y-4"
              >
                <h2 className="flex items-center gap-2 text-lg font-semibold">
                  <section.icon
                    className={`size-5 ${section.color}`}
                  />
                  {section.title}
                </h2>

                {section.items.length ? (
                  <ul className="space-y-3">
                    {section.items.map((item, index) => (
                      <li
                        key={index}
                        className="assessment-feedback-item text-sm"
                      >
                        {item}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    None reported.
                  </p>
                )}
              </section>
            ))}

            <section className="assessment-section space-y-4">

              <h2 className="flex items-center gap-2 text-lg font-semibold">
                <MessageSquare className="size-5" />
                Interview transcript
              </h2>

              {session.messages.map((message) => (
                <div
                  key={message.id}
                  className="space-y-2 border-b border-border pb-4"
                >
                  <p className="text-xs font-semibold text-muted-foreground">
                    {message.speaker === "interviewer"
                      ? "AI Interviewer"
                      : "Your answer"}
                  </p>

                  <p className="whitespace-pre-wrap bg-muted/30 p-3 text-sm">
                    {message.text}
                  </p>
                </div>
              ))}

            </section>

            <p className="text-center text-sm text-muted-foreground">
              This assessment is saved to your account.
            </p>
          </>
        )}
      </div>

<div className="assessment-integrity">
        <div className="assessment-integrity-heading">
          <p className="assessment-eyebrow">
            SESSION MONITORING
          </p>

          <h2 className="text-xl font-semibold">
            Interview integrity observations
          </h2>

          <p className="text-sm text-muted-foreground">
            Environment and connection observations are separate
            from interview performance. They do not establish
            cheating or verify a candidate's legal identity.
          </p>
        </div>

        <IntegrityReport interviewId={interviewId} />
      </div>
</AppShell>
  );
}
