import { useEffect, useState } from "react";

export function useInterviewTimer(
  startedAt: string | null | undefined,
  durationMinutes: number,
  active: boolean
) {
  const [now, setNow] = useState(Date.now);

  const startTime = startedAt
    ? Date.parse(startedAt)
    : NaN;

  const validStart = Number.isFinite(startTime);

  const validDuration =
    Number.isFinite(durationMinutes) &&
    durationMinutes > 0;

  useEffect(() => {
    if (!active || !validStart) return;

    setNow(Date.now());

    const interval = window.setInterval(() => {
      setNow(Date.now());
    }, 1000);

    return () => window.clearInterval(interval);
  }, [active, startedAt, validStart]);

  const elapsedSeconds = validStart
    ? Math.max(
        0,
        Math.floor((now - startTime) / 1000)
      )
    : 0;

  const durationSeconds = validDuration
    ? Math.round(durationMinutes * 60)
    : 0;

  const remainingSeconds = Math.max(
    0,
    durationSeconds - elapsedSeconds
  );

  const percentage = validDuration
    ? Math.min(
        100,
        Math.round(
          (elapsedSeconds / durationSeconds) * 100
        )
      )
    : 0;

  return {
    elapsedSeconds,
    remainingSeconds,
    percentage,
    validStart,
    validDuration,
    warning:
      active &&
      validStart &&
      validDuration &&
      remainingSeconds > 0 &&
      remainingSeconds <= 300,
    expired:
      active &&
      validStart &&
      validDuration &&
      remainingSeconds === 0,
  };
}

export function formatInterviewTime(
  seconds: number
) {
  const safeSeconds = Math.max(
    0,
    Math.floor(seconds)
  );

  const minutes = Math.floor(safeSeconds / 60);
  const remainder = safeSeconds % 60;

  return (
    String(minutes).padStart(2, "0") +
    ":" +
    String(remainder).padStart(2, "0")
  );
}
