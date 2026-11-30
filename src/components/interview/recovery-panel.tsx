import {
  AlertTriangle,
  CheckCircle2,
  PauseCircle,
} from "lucide-react";

import { Button } from "@/components/ui/button";

import {
  recoveryMessages,
  type RecoveryState,
} from "@/lib/interview-recovery";

interface RecoveryPanelProps {
  recovery: RecoveryState;
  onFullscreen: () => void;
}

export function RecoveryPanel({
  recovery,
  onFullscreen,
}: RecoveryPanelProps) {
  if (!recovery.paused) return null;

  return (
    <section
      role="status"
      className="space-y-4 rounded-lg border border-amber-500/40 bg-amber-500/5 p-4"
    >
      <div className="flex items-center gap-2">
        <PauseCircle className="size-6 text-amber-600" />

        <h2 className="font-semibold">
          Interview temporarily paused
        </h2>
      </div>

      <p className="flex items-center gap-2 text-sm">
        <CheckCircle2 className="size-4 text-green-600" />
        Submitted answers remain saved.
      </p>

      <ul className="space-y-2 text-sm">
        {recovery.reasons.map(reason => (
          <li
            key={reason}
            className="flex items-start gap-2"
          >
            <AlertTriangle className="mt-0.5 size-4 shrink-0 text-amber-600" />

            <span>
              {recoveryMessages[reason]}
            </span>
          </li>
        ))}
      </ul>

      {recovery.reasons.includes(
        "fullscreen_exit"
      ) && (
        <Button
          variant="outline"
          onClick={onFullscreen}
          className="w-full"
        >
          Restore fullscreen
        </Button>
      )}

      <p className="text-xs text-muted-foreground">
        Interview controls will become available
        when the required security conditions
        are restored. The interview timer
        continues running.
      </p>
    </section>
  );
}
