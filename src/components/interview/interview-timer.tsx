import {
  Clock,
  AlertTriangle,
} from "lucide-react";

import {
  useInterviewTimer,
  formatInterviewTime,
} from "@/hooks/use-interview-timer";

interface InterviewTimerProps {
  startedAt: string | null | undefined;
  durationMinutes: number;
  active: boolean;
}

export function InterviewTimer({
  startedAt,
  durationMinutes,
  active,
}: InterviewTimerProps) {
  const timer = useInterviewTimer(
    startedAt,
    durationMinutes,
    active
  );

  if (!active || !timer.validStart) {
    return null;
  }

  return (
    <section
      className="rounded-xl border bg-card p-4 space-y-3"
      aria-label="Interview timer"
    >
      <div className="flex items-center gap-2">
        <Clock className="h-4 w-4 text-primary" />

        <h3 className="text-sm font-semibold">
          Interview timer
        </h3>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <p className="text-xs text-muted-foreground">
            Elapsed time
          </p>

          <p className="text-2xl font-semibold tabular-nums">
            {formatInterviewTime(
              timer.elapsedSeconds
            )}
          </p>
        </div>

        {timer.validDuration && (
          <div>
            <p className="text-xs text-muted-foreground">
              Remaining time
            </p>

            <p
              className={
                "text-2xl font-semibold tabular-nums " +
                (timer.expired
                  ? "text-red-600"
                  : timer.warning
                    ? "text-amber-600"
                    : "")
              }
            >
              {formatInterviewTime(
                timer.remainingSeconds
              )}
            </p>
          </div>
        )}
      </div>

      {timer.validDuration && (
        <div
          className="h-2 overflow-hidden rounded-full bg-muted"
          role="progressbar"
          aria-label="Interview duration used"
          aria-valuenow={timer.percentage}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div
            className={
              "h-full rounded-full transition-all " +
              (timer.expired
                ? "bg-red-500"
                : timer.warning
                  ? "bg-amber-500"
                  : "bg-primary")
            }
            style={{
              width: `${timer.percentage}%`,
            }}
          />
        </div>
      )}

      {timer.warning && (
        <div
          role="status"
          className="flex gap-2 text-sm text-amber-600"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" />

          <p>Five minutes or less remaining.</p>
        </div>
      )}

      {timer.expired && (
        <div
          role="status"
          className="flex gap-2 text-sm text-red-600"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" />

          <p>
            Planned duration reached.
            Complete your remaining questions.
          </p>
        </div>
      )}
    </section>
  );
}
