import { InterviewTimer } from "@/components/interview/interview-timer";
import { interviewService } from "@/services/interview-service";
import { InterviewProgress } from "@/components/interview/interview-progress";
import { InterviewGuidance } from "@/components/interview/interview-guidance";
import { useEffect, useState, useRef, useCallback } from "react";

import { QuestionPlayer } from "@/components/interview/question-player";
import { VoiceRecorder } from "@/components/interview/voice-recorder";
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

import {
  sessionService,
  type InterviewSession,
} from "@/services/session-service";

import { useAuth } from "@/contexts/auth-context";

export const Route = createFileRoute("/interview/$interviewId")({
  component: InterviewPage,
});

function InterviewPage() {
  const { interviewId } = Route.useParams();
  const { user, ready } = useAuth();

  const [timerDuration, setTimerDuration] = useState(0);

  useEffect(() => {
    let active = true;

    setTimerDuration(0);

    if (!ready || !user) {
      return;
    }

    interviewService.get(interviewId)
      .then((interview) => {
        if (active) {
          setTimerDuration(interview.duration);
        }
      })
      .catch((error) => {
        console.warn("Unable to load interview duration", error);
      });

    return () => {
      active = false;
    };
  }, [interviewId, ready, user?.id]);


  const [session, setSession] =
    useState<InterviewSession | null>(null);

  const [restoring, setRestoring] = useState(true);
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState("");

  const [voiceBusy, setVoiceBusy] = useState(false);
  const [autoNarrate, setAutoNarrate] = useState(true);

  const voiceBusyRef = useRef(false);

  const handleVoiceBusy = useCallback((busy: boolean) => {
    voiceBusyRef.current = busy;
    setVoiceBusy(busy);
  }, []);

  const handleTranscript = useCallback((text: string) => {
    setAnswer((previous) => {
      if (!previous.trim()) return text;

      const combined = previous.trim() + "\n\n" + text;

      return combined.length <= 4000
        ? combined
        : previous;
    });
  }, []);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);

  const lock = useRef(false);
  const generation = useRef(0);

  useEffect(() => {
    const current = ++generation.current;

    lock.current = false;
    setSession(null);
    setAnswer("");
    setError("");
    setLoading(false);
    setRestoring(true);

    if (!ready) return;

    if (!user) {
      setRestoring(false);
      return;
    }

    sessionService.get(interviewId)
      .then((result) => {
        if (generation.current === current) {
          setSession(result);
        }
      })
      .catch((err) => {
        if (generation.current === current) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to restore interview."
          );
        }
      })
      .finally(() => {
        if (generation.current === current) {
          setRestoring(false);
        }
      });

    return () => {
      generation.current++;
    };
  }, [interviewId, user, ready, reload]);

  const latest = session?.messages.at(-1);

  const currentQuestion =
    latest?.speaker === "interviewer"
      ? latest
      : null;

  useEffect(() => {
    voiceBusyRef.current = false;
    setVoiceBusy(false);
  }, [interviewId, currentQuestion?.id]);

  const answered = session?.questionsAnswered ?? 0;
  const total = session?.totalQuestions ?? 5;

  const progress = Math.min(
    100,
    (answered / total) * 100
  );

  const completed = session?.status === "completed";

  async function runAction(
    action: () => Promise<InterviewSession>,
    clearAnswer = false
  ) {
    if (lock.current) return;

    const current = generation.current;

    lock.current = true;
    setLoading(true);
    setError("");

    try {
      const result = await action();

      if (generation.current !== current) return;

      setSession(result);

      if (clearAnswer) {
        setAnswer("");
      }
    } catch (err) {
      if (generation.current !== current) return;

      setError(
        err instanceof Error
          ? err.message
          : "Interview request failed."
      );

      // Recover if the server saved data but
      // the browser did not receive the response.
      try {
        const restored =
          await sessionService.get(interviewId);

        if (generation.current === current) {
          setSession(restored);

          if (
            clearAnswer &&
            restored.questionsAnswered > answered
          ) {
            setAnswer("");
          }
        }
      } catch {
        // Preserve the original error and draft.
      }
    } finally {
      if (generation.current === current) {
        lock.current = false;
        setLoading(false);
      }
    }
  }

  async function startInterview() {
    await runAction(
      () => sessionService.start(interviewId)
    );
  }

  async function submitAnswer() {
    if (
      !currentQuestion ||
      !answer.trim() ||
      voiceBusyRef.current
    ) return;

    await runAction(
      () => sessionService.answer(
        interviewId,
        currentQuestion.id,
        answer.trim()
      ),
      true
    );
  }

  async function finishInterview() {
    await runAction(
      () => sessionService.complete(interviewId)
    );
  }

  return (
    <AppShell title="Live AI interview">
      <PageTitle
        title="Live AI interview"
        description="Practice with your AI interviewer using voice or text."
      />

      <div className="mx-auto max-w-4xl space-y-6">

        {error && (
          <div
            role="alert"
            className="space-y-3 border border-destructive/30 p-4 text-sm text-destructive"
          >
            <p>{error}</p>

            <Button
              variant="outline"
              disabled={loading}
              onClick={() => setReload((n) => n + 1)}
            >
              Reload saved session
            </Button>
          </div>
        )}

        {restoring ? (
          <section className="flex items-center justify-center gap-3 border border-border p-8">
            <Loader2 className="size-5 animate-spin" />
            Loading saved interview...
          </section>
        ) : !session ? (
          <section className="space-y-4 border border-border bg-card p-6">
            <p>Unable to load this interview.</p>

            <Button asChild>
              <Link to="/interviews">
                Back to interviews
              </Link>
            </Button>
          </section>
        ) : completed && session.report ? (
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
                {session.report.score}/100
              </p>

              <p className="mt-3 text-xs text-muted-foreground">
                Preliminary AI feedback, not a hiring decision.
              </p>
            </div>

            {[
              {
                title: "Strengths",
                items: session.report.strengths,
              },
              {
                title: "Areas for improvement",
                items: session.report.improvements,
              },
              {
                title: "Skills not assessed",
                items: session.report.not_assessed,
              },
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

            <p className="text-sm text-success">
              Your interview and assessment are saved to your account.
            </p>

            <Button asChild className="w-full">
              <Link
                to="/reports/$interviewId"
                params={{ interviewId }}
              >
                View assessment report
              </Link>
            </Button>

            <Button
              asChild
              variant="outline"
              className="w-full"
            >
              <Link to="/dashboard">
                Return to dashboard
              </Link>
            </Button>

          </section>
        ) : session.status !== "scheduled" ? (
          <section className="space-y-4 border border-border bg-card p-6">
            <p>This interview is {session.status}.</p>

            <Button asChild>
              <Link to="/interviews">
                Back to interviews
              </Link>
            </Button>
          </section>
        ) : !session.jd ? (
          <section className="space-y-4 border border-border bg-card p-6">
            <h2 className="font-semibold">
              Job description required
            </h2>

            <p className="text-sm text-muted-foreground">
              Prepare your job description before starting.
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

              <div className="flex items-center justify-between">
                <h2 className="font-semibold">
                  Interview progress
                </h2>

                <span className="text-sm text-muted-foreground">
                  {answered} / {total} answered
                </span>
              </div>


              <InterviewTimer
                startedAt={session?.startedAt}
                durationMinutes={timerDuration}
                active={
                  session?.status === "scheduled" &&
                  Boolean(session?.startedAt) &&
                  answered < total
                }
              />
<InterviewProgress
                answered={answered}
                total={total}
              />
              <InterviewGuidance />

              <p className="text-xs text-muted-foreground">
                Your submitted answers are saved automatically.
              </p>
            </section>

            {!session.startedAt ? (
              <section className="space-y-4 border border-border bg-card p-6">

                <h2 className="flex items-center gap-2 font-semibold">
                  <Bot className="size-6 text-primary" />
                  Ready to begin?
                </h2>

                <p className="text-sm text-muted-foreground">
                  Your AI interviewer will ask {total} questions
                  based on your job description.
                </p>

                <Button
                  className="w-full"
                  disabled={loading}
                  onClick={() => void startInterview()}
                >
                  {loading
                    ? "Generating first question..."
                    : "Begin interview"}
                </Button>

              </section>
            ) : answered >= total ? (
              <section className="space-y-4 border border-border bg-card p-6">

                <h2 className="font-semibold">
                  All questions answered
                </h2>

                <p className="text-sm text-muted-foreground">
                  Generate your personalized assessment report.
                </p>

                <Button
                  className="w-full"
                  disabled={loading}
                  onClick={() => void finishInterview()}
                >
                  {loading
                    ? "Generating assessment..."
                    : "Generate assessment report"}
                </Button>

              </section>
            ) : currentQuestion ? (
              <section className="space-y-5 border border-border bg-card p-6">

                <h2 className="flex items-center gap-2 font-semibold">
                  <Bot className="size-6 text-primary" />
                  AI Interviewer
                </h2>

                <div className="border border-border bg-muted/30 p-4">
                  <p className="mb-2 text-xs text-muted-foreground">
                    Question {answered + 1} of {total}
                  </p>

                  <p className="font-medium">
                    {currentQuestion.text}
                  </p>
                </div>

                <div className="flex items-center justify-between gap-3">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={autoNarrate}
                      disabled={loading || voiceBusy}
                      onChange={(event) =>
                        setAutoNarrate(event.target.checked)
                      }
                    />
                    Automatically speak questions
                  </label>
                </div>

                <QuestionPlayer
                  key={`player-${currentQuestion.id}`}
                  interviewId={interviewId}
                  questionId={currentQuestion.id}
                  autoPlay={autoNarrate}
                  disabled={loading || voiceBusy}
                />

                <VoiceRecorder
                  key={`recorder-${currentQuestion.id}`}
                  interviewId={interviewId}
                  questionId={currentQuestion.id}
                  disabled={loading || answer.length > 0}
                  onTranscript={handleTranscript}
                  onBusyChange={handleVoiceBusy}
                />

                <p className="text-xs text-muted-foreground">
                  Clear an existing answer before recording
                  a replacement. Review your transcription
                  before submitting.
                </p>

                <label
                  htmlFor="candidate-answer"
                  className="text-sm font-medium"
                >
                  Your answer
                </label>

                <Textarea
                  id="candidate-answer"
                  rows={7}
                  maxLength={4000}
                  value={answer}
                  disabled={loading || voiceBusy}
                  placeholder="Type your answer or record your voice above..."
                  onChange={(event) => {
                    setAnswer(event.target.value);
                  }}
                />

                <p className="text-right text-xs text-muted-foreground">
                  {answer.length}/4000 characters
                </p>

                <Button
                  className="w-full gap-2"
                  disabled={loading || voiceBusy || !answer.trim()}
                  onClick={() => void submitAnswer()}
                >
                  {loading ? (
                    <>
                      <Loader2 className="size-4 animate-spin" />
                      Processing answer...
                    </>
                  ) : (
                    <>
                      <Send className="size-4" />
                      Submit answer
                    </>
                  )}
                </Button>

              </section>
            ) : (
              <p>Unable to locate the current question.</p>
            )}

            {loading && (
              <p
                role="status"
                className="text-center text-sm text-muted-foreground"
              >
                Ollama is processing your request.
                Please wait.
              </p>
            )}
          </>
        )}

        {session && session.messages.length > 0 && (
          <section className="space-y-4 border border-border bg-card p-6">

            <h2 className="flex items-center gap-2 font-semibold">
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
        )}

      </div>
    </AppShell>
  );
}
