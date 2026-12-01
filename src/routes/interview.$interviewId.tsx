import { AIInterviewer } from "@/components/interview/ai-interviewer";
import { useInterviewRecovery } from "@/hooks/use-interview-recovery";
import { RecoveryPanel } from "@/components/interview/recovery-panel";
import { useSecurityEventDelivery } from "@/hooks/use-security-event-delivery";
import { assessmentDisplay } from "@/lib/assessment-display";
import { useSecurityHeartbeat } from "@/hooks/use-security-heartbeat";
import { ProctoringPrivacy } from "@/components/interview/proctoring-privacy";
import { useInterviewSecurity } from "@/hooks/use-interview-security";
import { SecurityPanel } from "@/components/interview/security-panel";
import { CandidateCamera } from "@/components/interview/candidate-camera";
import { InterviewTimer } from "@/components/interview/interview-timer";
import { interviewService } from "@/services/interview-service";
import { InterviewProgress } from "@/components/interview/interview-progress";
import { InterviewGuidance } from "@/components/interview/interview-guidance";
import { useEffect, useState, useRef, useCallback } from "react";

import { QuestionPlayer } from "@/components/interview/question-player";
import { createAudioCoordinator } from "@/lib/audio-coordinator";
import { VoiceRecorder } from "@/components/interview/voice-recorder";
import { createFileRoute, Link } from "@tanstack/react-router";

import {
  Bot,
  Loader2,
  Send,
  CheckCircle2,
  MessageSquare,
} from "lucide-react";

import { ExamRoomShell } from "@/components/interview/exam-room-shell";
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

  const [cameraActive, setCameraActive] = useState(false);

  const [presencePassed, setPresencePassed] = useState(false);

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

  const eventDelivery = useSecurityEventDelivery(
    interviewId,
    Boolean(
      ready &&
      user &&
      session?.interviewId === interviewId &&
      session?.status === "scheduled" &&
      session?.startedAt
    )
  );

  const security = useInterviewSecurity(
    session?.status === "scheduled",
    session?.status === "scheduled" &&
      Boolean(session?.startedAt),
    eventDelivery.record
  );

  const heartbeat = useSecurityHeartbeat(
    interviewId,
    Boolean(
      ready &&
      user &&
      session?.status === "scheduled" &&
      session?.jd
    ),
    {
      fullscreen: security.fullscreen,
      visible: security.visible,
      focused: security.focused,
      camera_ready: cameraActive,
    }
  );



  const recovery = useInterviewRecovery({
    active: Boolean(
      ready &&
      user &&
      session?.interviewId === interviewId &&
      session?.status === "scheduled" &&
      session?.startedAt
    ),
    fullscreen: security.fullscreen,
    visible: security.visible,
    focused: security.focused,
    cameraReady: cameraActive,
    connected: heartbeat.connected,
    serverReady: heartbeat.serverReady,
  });

  const [restoring, setRestoring] = useState(true);
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState("");

  const [voiceBusy, setVoiceBusy] = useState(false);
  const [playbackBusy, setPlaybackBusy] = useState(false);
  const [audioCoordinator] = useState(createAudioCoordinator);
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

  const assessment = assessmentDisplay(
    session?.report?.score,
    session?.report?.assessment_details
  );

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
    if (!security.ready) {
      setError(
        "Restore fullscreen and interview window focus to continue."
      );
      return;
    }

    if (!presencePassed) {
      setError(
        "Complete automated presence verification first."
      );
      return;
    }

    if (!cameraActive) {
      setError(
        "Camera access is required. Enable your camera to continue."
      );
      return;
    }

    if (!(await heartbeat.send())) {
      setError(
        "Security connection not ready. Restore camera and fullscreen, then retry."
      );
      return;
    }


    await runAction(
      () => sessionService.start(interviewId)
    );
  }

  async function submitAnswer() {
    if (recovery.paused) {
      setError(
        "Restore interview security requirements before continuing."
      );
      return;
    }

    if (!security.ready) {
      setError(
        "Restore fullscreen and interview window focus to continue."
      );
      return;
    }

    if (!cameraActive) {
      setError(
        "Camera access is required. Enable your camera to continue."
      );
      return;
    }

    if (
      !currentQuestion ||
      !answer.trim() ||
      voiceBusyRef.current ||
      audioCoordinator.current() !== null
    ) return;

    if (!(await heartbeat.send())) {
      setError(
        "Security connection not ready. Restore camera and fullscreen, then retry."
      );
      return;
    }


    if (audioCoordinator.current() !== null) {
      setError("Finish the active audio operation first.");
      return;
    }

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
    if (recovery.paused) {
      setError(
        "Restore interview security requirements before continuing."
      );
      return;
    }

    if (!security.ready) {
      setError(
        "Restore fullscreen and interview window focus to continue."
      );
      return;
    }

    if (!cameraActive) {
      setError(
        "Camera access is required. Enable your camera to continue."
      );
      return;
    }

    if (!(await heartbeat.send())) {
      setError(
        "Security connection not ready. Restore camera and fullscreen, then retry."
      );
      return;
    }


    if (!(await eventDelivery.flush())) {
      setError(
        "Security observations are still being saved. Please retry."
      );
      return;
    }

    await runAction(
      () => sessionService.complete(interviewId)
    );
  }

  return (
    <ExamRoomShell
      active={Boolean(session?.status === "scheduled" && session?.jd)}
      secure={Boolean(
        cameraActive &&
        security.ready &&
        heartbeat.serverReady &&
        !recovery.paused &&
        (session?.startedAt || presencePassed)
      )}
    >
      <div className="exam-room-grid">
        <div className="exam-main-column">

        <RecoveryPanel
          recovery={recovery}
          onFullscreen={() =>
            void security.enterFullscreen()
          }
        />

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
                {assessment.label}
              </p>

              <p className="mt-2 text-5xl font-bold text-primary">
                {assessment.value}
              </p>

              <p className="mt-3 text-xs text-muted-foreground">
                {assessment.description}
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
            <section className="exam-progress-panel">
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
              <details className="exam-disclosure">
                <summary>Interview instructions</summary>
                <div className="pt-3">
                  <InterviewGuidance />
                </div>
              </details>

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
                  disabled={loading || !cameraActive || !presencePassed || !security.ready || !heartbeat.serverReady || recovery.paused}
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
                  disabled={loading || !cameraActive || !security.ready || !heartbeat.serverReady || recovery.paused}
                  onClick={() => void finishInterview()}
                >
                  {loading
                    ? "Generating assessment..."
                    : "Generate assessment report"}
                </Button>

              </section>
            ) : currentQuestion ? (
              <section className="exam-question-panel">

                <AIInterviewer
                  speaking={playbackBusy}
                  voiceBusy={voiceBusy}
                  processing={loading}
                  paused={recovery.paused}
                  questionNumber={answered + 1}
                  totalQuestions={total}
                />

                <div className="exam-question-text">


                  <p className="text-lg font-medium leading-relaxed">
                    {currentQuestion.text}
                  </p>
                </div>

                <div className="flex items-center justify-between gap-3">
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={autoNarrate}
                      disabled={loading || voiceBusy || !cameraActive || !security.ready || !heartbeat.serverReady || recovery.paused}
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
                  coordinator={audioCoordinator}
                  onBusyChange={setPlaybackBusy}
                  disabled={loading || voiceBusy || !cameraActive || !security.ready || !heartbeat.serverReady || recovery.paused}
                />

                {playbackBusy && (
                  <p role="status" className="text-sm text-muted-foreground">
                    Wait for the interviewer to finish speaking,
                    or stop playback before recording.
                  </p>
                )}

                <VoiceRecorder
                  key={`recorder-${currentQuestion.id}`}
                  interviewId={interviewId}
                  questionId={currentQuestion.id}
                  coordinator={audioCoordinator}
                  disabled={loading || playbackBusy || !cameraActive || answer.length > 0 || !security.ready || !heartbeat.serverReady || recovery.paused}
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
                  Your response
                </label>

                <Textarea
                  id="candidate-answer"
                  rows={4}
                  maxLength={4000}
                  value={answer}
                  disabled={loading || voiceBusy || !cameraActive || !security.ready || !heartbeat.serverReady || recovery.paused}
                  className="min-h-24 resize-y"
                  placeholder="Type your answer or hold SPACE to speak..."
                  onChange={(event) => {
                    setAnswer(event.target.value);
                  }}
                />

                <p className="text-right text-xs text-muted-foreground">
                  {answer.length}/4000 characters
                </p>

                <Button
                  className="w-full gap-2 rounded-xl py-5"
                  disabled={loading || voiceBusy || playbackBusy || !cameraActive || !answer.trim() || !security.ready || !heartbeat.serverReady || recovery.paused}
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


        </div>

        <aside className="exam-monitor-column">
          {session &&
            session.status === "scheduled" &&
            session.jd && (
            <div className="exam-monitor-stack">
              <CandidateCamera
              key={interviewId}
              interviewId={interviewId}
              onCameraStatusChange={setCameraActive}
              requireVerification={!session.startedAt}
              onVerificationPassed={setPresencePassed}
            />

              {!cameraActive && (
                <div
                  role="alert"
                  className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm text-destructive"
                >
                  <p className="font-semibold">Camera access required</p>
                  <p className="mt-1">
                    Interview controls require one visible face and
                    an active camera.
                  </p>
                </div>
              )}
              <details className="exam-disclosure">
                <summary>Camera and privacy information</summary>
                <div className="pt-3">
                  <ProctoringPrivacy />
                </div>
              </details>

              <div
                role="status"
                className="rounded-lg border p-3 text-sm"
              >
                <p className="font-semibold">
                  Backend security connection
                </p>

                <p className={
                  heartbeat.connected
                    ? "text-green-600"
                    : "text-amber-600"
                }>
                  {heartbeat.connected
                    ? heartbeat.serverReady
                      ? "Connected — security requirements accepted"
                      : "Connected — waiting for security requirements"
                    : "Connecting to security server..."}
                </p>

                {heartbeat.error && (
                  <p className="mt-1 text-destructive">
                    {heartbeat.error}
                  </p>
                )}
              </div>

              {(eventDelivery.pendingCount > 0 ||
                eventDelivery.error ||
                eventDelivery.overflow) && (
                <div
                  role="status"
                  className="rounded-lg border p-3 text-sm"
                >
                  <p className="font-semibold">
                    Security observation delivery
                  </p>

                  <p>
                    Pending observations: {eventDelivery.pendingCount}
                  </p>

                  {eventDelivery.error && (
                    <p className="text-amber-600">
                      Delivery will retry automatically.
                    </p>
                  )}

                  {eventDelivery.overflow && (
                    <p className="text-destructive">
                      Monitoring queue capacity exceeded.
                      Some observations may not have been saved.
                    </p>
                  )}
                </div>
              )}

              <SecurityPanel
                security={security}
                started={Boolean(session.startedAt)}
              />





            </div>
          )}

        {session && session.messages.length > 0 && (
          <details className="exam-disclosure">
            <summary>
              <span className="inline-flex items-center gap-2">
                <MessageSquare className="size-4" />
                Interview transcript
              </span>
            </summary>
            <div className="exam-transcript space-y-3 pt-3">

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

          </div>
          </details>
        )}
        </aside>
      </div>
    </ExamRoomShell>
  );
}
