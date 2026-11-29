import { Mic } from "lucide-react";

interface RecordingIndicatorProps {
  elapsedSeconds: number;
  maxSeconds?: number;
}

export function RecordingIndicator({
  elapsedSeconds,
  maxSeconds = 120,
}: RecordingIndicatorProps) {
  const elapsed = Math.max(
    0,
    Math.floor(elapsedSeconds)
  );

  const minutes = Math.floor(elapsed / 60);
  const seconds = elapsed % 60;

  const formatted =
    String(minutes).padStart(2, "0") +
    ":" +
    String(seconds).padStart(2, "0");

  const percentage = Math.min(
    100,
    (elapsed / Math.max(1, maxSeconds)) * 100
  );

  return (
    <div className="rounded-xl border border-red-500/30 bg-red-500/5 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full bg-red-500 animate-pulse" />

          <Mic className="h-4 w-4 text-red-500" />

          <span className="text-sm font-medium">
            Recording answer
          </span>
        </div>

        <span className="font-mono text-sm">
          {formatted}
        </span>
      </div>

      <div
        className="h-1.5 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-label="Recording duration"
        aria-valuemin={0}
        aria-valuemax={maxSeconds}
        aria-valuenow={Math.min(elapsed, maxSeconds)}
      >
        <div
          className="h-full rounded-full bg-red-500 transition-all"
          style={{ width: `${percentage}%` }}
        />
      </div>

      <p className="text-xs text-muted-foreground">
        Speak clearly. Stop recording when you
        finish your answer.
      </p>

      {maxSeconds - elapsed <= 15 && (
        <p role="status" className="text-xs text-red-600">
          Recording time limit approaching or reached.
        </p>
      )}
    </div>
  );
}
