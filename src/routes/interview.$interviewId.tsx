import { useEffect, useState, useRef } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import {
  Bot,
  Loader2,
  Send,
  CheckCircle2,
  MessageSquare,
} from "lucide-react";

import { AppShell, PageTitle } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";

import {
  localAI,
  type JDAnalysis,
  type InterviewTurn,
  type InterviewReport,
} from "@/services/local-ai";

import {
  interviewService,
  sessionService,
} from "@/services/mock-store";

import type { InterviewMessage } from "@/types/interview-ai";

export const Route = createFileRoute("/interview/$interviewId")({
  component: InterviewPage,
});

const TOTAL_QUESTIONS = 5;

interface Preparation {
  jd: string;
  analysis: JDAnalysis;
}

function InterviewPage() {
  const { interviewId } = Route.useParams();

  const [prep, setPrep] = useState<Preparation | null>(null);
  const [ready, setReady] = useState(false);
  const [history, setHistory] = useState<InterviewTurn[]>([]);
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [report, setReport] = useState<InterviewReport | null>(null);
  const [finished, setFinished] = useState(false);

  const lock = useRef(false);

  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(
        `interview-prep:${interviewId}`
      );

      setPrep(saved ? JSON.parse(saved) : null);
    } catch {
      setPrep(null);
    } finally {
      setReady(true);
    }
  }, [interviewId]);

  function saveTranscript(turns: InterviewTurn[]) {
    const messages: InterviewMessage[] = turns.flatMap(
      (turn, index) => [
        {
          id: `question-${index}`,
          speaker: "interviewer" as const,
          text: turn.question,
          createdAt: new Date().toISOString(),
        },
        {
          id: `answer-${index}`,
          speaker: "candidate" as const,
          text: turn.answer,
          createdAt: new Date().toISOString(),
        },
      ]
    );

    sessionService.save(interviewId, messages);
  }

  async function nextQuestion(turns: InterviewTurn[]) {
    if (!prep || lock.current) return;

    lock.current = true;
    setLoading(true);
    setError("");

    try {
      const result = await localAI.generateQuestion(
        prep.jd,
        turns
      );

      if (!result.question?.trim()) {
        throw new Error("AI returned an empty question.");
      }

      setQuestion(result.question);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Question generation failed."
      );
    } finally {
      setLoading(false);
      lock.current = false;
    }
  }

  async function finishInterview(turns: InterviewTurn[]) {
    if (!prep || lock.current || turns.length === 0) return;

    lock.current = true;
    setFinished(true);
    setLoading(true);
    setError("");

    try {
      const result = await localAI.generateReport(
        prep.jd,
        turns
      );

      localStorage.setItem(
        `interview-report:${interviewId}`,
        JSON.stringify(result)
      );

      saveTranscript(turns);

      interviewService.update(interviewId, {
        status: "completed",
        score: result.score,
        questionsAnswered: turns.length,
      });

      setReport(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Report generation failed."
      );
    } finally {
      setLoading(false);
      lock.current = false;
    }
  }

  async function submitAnswer() {
    if (
      !question ||
      !answer.trim() ||
      lock.current ||
      finished
    ) return;

    const updated = [
      ...history,
      {
        question,
        answer: answer.trim(),
      },
    ];

    setHistory(updated);
    setAnswer("");
    setQuestion("");

    if (updated.length >= TOTAL_QUESTIONS) {
      await finishInterview(updated);
    } else {
      await nextQuestion(updated);
    }
  }

  return (
    <AppShell title="Live AI interview">
      <PageTitle
        title="Live AI interview"
        description="Personalized interview powered by your local AI model."
      />

      <div className="mx-auto max-w-4xl space-y-6">
        {!ready ? (
          <p>Loading interview...</p>
        ) : !prep ? (
          <section className="space-y-4 border border-border bg-card p-6">
            <h2 className="font-semibold">
              Job description required
            </h2>

            <p className="text-sm text-muted-foreground">
              Analyze a job description before starting.
            </p>

            <Button asChild>
              <Link
                to="/prep/$interviewId"
                params={{ interviewId }}
              >
                Prepare interview
              </Link>
            </Button>
          </section>
        ) : (
          <>
            <section className="space-y-4 border border-border bg-card p-6">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs text-muted-foreground">
                    Interview role
                  </p>
                  <h2 className="font-semibold">
                    {prep.analysis.role}
                  </h2>
                </div>

                <span className="text-sm">
                  {history.length}/{TOTAL_QUESTIONS} answered
                </span>
              </div>

              <Progress
                value={
                  (history.length / TOTAL_QUESTIONS) * 100
                }
              />
            </section>

            {!finished && (
              <section className="space-y-5 border border-border bg-card p-6">
                <div className="flex flex-col items-center gap-3 py-4">
                  <div className="flex size-20 items-center justify-center rounded-full bg-primary text-primary-foreground">
                    <Bot className="size-10" />
                  </div>

                  <h2 className="font-semibold">
                    AI Interviewer
                  </h2>

                  <p className="text-sm text-muted-foreground">
                    Powered by local Ollama
                  </p>
                </div>

                {loading && (
                  <div role="status" className="flex items-center justify-center gap-2 p-4 text-sm">
                    <Loader2 className="size-5 animate-spin" />
                    AI is preparing your question...
                  </div>
                )}

                {!question && !loading && (
                  <Button
                    className="w-full"
                    onClick={() => void nextQuestion(history)}
                  >
                    {history.length === 0 && !error
                      ? "Begin interview"
                      : "Generate next question"}
                  </Button>
                )}

                {question && (
                  <>
                    <div className="space-y-2 border border-border bg-muted/30 p-5">
                      <p className="text-xs font-medium text-muted-foreground">
                        Question {history.length + 1} of {TOTAL_QUESTIONS}
                      </p>

                      <p className="text-lg font-medium">
                        {question}
                      </p>
                    </div>

                    <Textarea
                      rows={6}
                      value={answer}
                      maxLength={4000}
                      disabled={loading}
                      placeholder="Enter your answer here..."
                      onChange={(event) =>
                        setAnswer(event.target.value)
                      }
                    />

                    <Button
                      className="w-full gap-2"
                      disabled={!answer.trim() || loading}
                      onClick={() => void submitAnswer()}
                    >
                      <Send className="size-4" />
                      Submit answer
                    </Button>
                  </>
                )}

                <Button
                  variant="outline"
                  className="w-full"
                  disabled={loading || history.length === 0}
                  onClick={() => {
                    if (window.confirm("End this interview and generate your report?")) {
                      void finishInterview(history);
                    }
                  }}
                >
                  End interview
                </Button>
              </section>
            )}

            {error && (
              <div role="alert" className="border border-destructive/30 p-4 text-sm text-destructive">
                {error}
              </div>
            )}

            {finished && loading && (
              <section role="status" className="flex items-center justify-center gap-3 border border-border p-8">
                <Loader2 className="size-6 animate-spin" />
                Generating your assessment report...
              </section>
            )}

            {finished && !loading && !report && (
              <Button
                onClick={() => void finishInterview(history)}
              >
                Retry report generation
              </Button>
            )}

            {report && (
              <section className="space-y-6 border border-border bg-card p-6">
                <h2 className="flex items-center gap-2 text-xl font-semibold">
                  <CheckCircle2 className="size-6 text-success" />
                  Interview completed
                </h2>

                <div className="border border-border bg-muted/30 p-6 text-center">
                  <p className="text-sm text-muted-foreground">
                    AI assessment score
                  </p>
                  <p className="mt-2 text-5xl font-bold text-primary">
                    {report.score}/100
                  </p>
                  <p className="mt-3 text-xs text-muted-foreground">
                    Preliminary AI feedback, not a hiring decision.
                  </p>
                </div>

                {[
                  { title: "Strengths", items: report.strengths },
                  { title: "Areas for improvement", items: report.improvements },
                  { title: "Skills not assessed", items: report.not_assessed },
                ].map((section) => (
                  <div key={section.title}>
                    <h3 className="mb-2 font-semibold">
                      {section.title}
                    </h3>

                    {section.items.length ? (
                      <ul className="list-disc space-y-2 pl-5 text-sm">
                        {section.items.map((item, index) => (
                          <li key={index}>{item}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-sm text-muted-foreground">
                        None reported.
                      </p>
                    )}
                  </div>
                ))}

                <Button asChild className="w-full">
                  <Link to="/dashboard">
                    Return to dashboard
                  </Link>
                </Button>
              </section>
            )}

            {history.length > 0 && (
              <section className="space-y-4 border border-border bg-card p-6">
                <h2 className="flex items-center gap-2 font-semibold">
                  <MessageSquare className="size-5" />
                  Interview transcript
                </h2>

                {history.map((turn, index) => (
                  <div key={index} className="space-y-3 border-b border-border pb-4">
                    <p className="text-sm font-semibold">
                      Q{index + 1}. {turn.question}
                    </p>

                    <p className="whitespace-pre-wrap bg-muted/30 p-3 text-sm">
                      {turn.answer}
                    </p>
                  </div>
                ))}
              </section>
            )}
          </>
        )}
      </div>
    </AppShell>
  );
}
