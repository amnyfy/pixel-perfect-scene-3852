import { AudioLines, ShieldAlert } from "lucide-react";

interface AIInterviewerProps {
  speaking: boolean;
  voiceBusy: boolean;
  processing: boolean;
  paused: boolean;
  questionNumber: number;
  totalQuestions: number;
}

export function AIInterviewer({
  speaking,
  voiceBusy,
  processing,
  paused,
  questionNumber,
  totalQuestions,
}: AIInterviewerProps) {
  const state = paused
    ? "paused"
    : processing
      ? "processing"
      : speaking
        ? "speaking"
        : voiceBusy
          ? "listening"
          : "ready";

  const labels = {
    paused: "Session paused",
    processing: "Processing your interview",
    speaking: "Speaking question",
    listening: "Voice input active",
    ready: "Ready for your response",
  };

  return (
    <div className="ai-interviewer" data-state={state}>
      <div className="ai-orb" aria-hidden="true">
        <div className="ai-orb-ring" />

        <div className="ai-orb-core">
          {state === "paused" ? (
            <ShieldAlert className="size-6" />
          ) : (
            <div className="ai-waveform">
              {[12, 22, 32, 19, 27, 14].map((height, index) => (
                <span
                  key={index}
                  style={{
                    height: `${height}px`,
                    animationDelay: `${index * 90}ms`,
                  }}
                />
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <h2 className="text-base font-semibold tracking-tight">
            AI Interviewer
          </h2>
          <AudioLines className="size-4 text-primary" />
        </div>

        <p
          role="status"
          aria-live="polite"
          className="ai-interviewer-status"
        >
          {labels[state]}
        </p>

        <p className="mt-1 text-xs text-muted-foreground">
          Question {questionNumber} of {totalQuestions}
        </p>
      </div>
    </div>
  );
}
