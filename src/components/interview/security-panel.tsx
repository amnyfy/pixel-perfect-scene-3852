import {
  ShieldCheck,
  ShieldAlert,
  Maximize,
  Eye,
  Monitor,
  AlertTriangle,
} from "lucide-react";

import { Button } from "@/components/ui/button";

import type {
  useInterviewSecurity,
} from "@/hooks/use-interview-security";

interface Props {
  security: ReturnType<typeof useInterviewSecurity>;
  started: boolean;
}

export function SecurityPanel({
  security,
  started,
}: Props) {
  const checks = [
    {
      label: "Fullscreen mode",
      passed: security.fullscreen,
      icon: Maximize,
    },
    {
      label: "Interview tab visible",
      passed: security.visible,
      icon: Eye,
    },
    {
      label: "Interview window focused",
      passed: security.focused,
      icon: Monitor,
    },
  ];

  return (
    <section className="space-y-4 rounded-xl border p-5">
      <div className="flex items-center gap-2">
        {security.ready ? (
          <ShieldCheck className="size-5 text-green-600" />
        ) : (
          <ShieldAlert className="size-5 text-amber-600" />
        )}

        <h3 className="font-semibold">
          Interview security
        </h3>
      </div>

      <p className="text-sm text-muted-foreground">
        Remain in fullscreen and keep the interview
        window active. Security interruptions may
        temporarily lock interview controls.
      </p>

      <div className="space-y-2">
        {checks.map(check => (
          <div
            key={check.label}
            className="flex items-center justify-between rounded-lg border p-3"
          >
            <div className="flex items-center gap-2">
              <check.icon className="size-4" />
              <span className="text-sm">
                {check.label}
              </span>
            </div>

            <span
              className={
                check.passed
                  ? "text-sm text-green-600"
                  : "text-sm text-amber-600"
              }
            >
              {check.passed ? "Active" : "Required"}
            </span>
          </div>
        ))}
      </div>

      {!security.fullscreen && (
        <Button
          type="button"
          onClick={() => void security.enterFullscreen()}
        >
          <Maximize className="mr-2 size-4" />
          Enter fullscreen
        </Button>
      )}

      {security.ready ? (
        <div className="rounded-lg bg-green-500/10 p-3 text-sm text-green-600">
          Browser security requirements satisfied.
        </div>
      ) : (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-lg bg-amber-500/10 p-3 text-sm text-amber-600"
        >
          <AlertTriangle className="size-5 shrink-0" />

          <div>
            <p className="font-semibold">
              {started
                ? "Interview controls paused"
                : "Security setup required"}
            </p>

            <p>
              Restore fullscreen and return to the
              interview window to continue.
            </p>
          </div>
        </div>
      )}

      {started && (
        <div className="grid grid-cols-3 gap-2">
          {[
            {
              label: "Tab switches",
              value: security.counts.tabSwitches,
            },
            {
              label: "Focus losses",
              value: security.counts.focusLosses,
            },
            {
              label: "Fullscreen exits",
              value: security.counts.fullscreenExits,
            },
          ].map(item => (
            <div
              key={item.label}
              className="rounded-lg border p-3 text-center"
            >
              <p className="text-xl font-bold">
                {item.value}
              </p>

              <p className="text-xs text-muted-foreground">
                {item.label}
              </p>
            </div>
          ))}
        </div>
      )}

      {security.error && (
        <p role="alert" className="text-sm text-destructive">
          {security.error}
        </p>
      )}
    </section>
  );
}
