import { useEffect, useState } from "react";

import {
  ShieldCheck,
  ShieldAlert,
  Layers,
  Monitor,
  Minimize,
  CameraOff,
  RefreshCw,
  Clock,
} from "lucide-react";

import { Button } from "@/components/ui/button";

import {
  integrityService,
} from "@/services/integrity-service";

type ReportData = Awaited<
  ReturnType<typeof integrityService.get>
>;

const eventLabels: Record<string, string> = {
  tab_hidden: "Interview tab hidden",
  window_blur: "Interview window lost focus",
  fullscreen_exit: "Fullscreen exited",
  camera_not_ready: "Camera requirement interrupted",
  security_restored: "Security environment restored",
};

export function IntegrityReport({
  interviewId,
}: {
  interviewId: string;
}) {
  const [data, setData] =
    useState<ReportData | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    setData(null);
    setLoading(true);
    setError("");

    integrityService
      .get(interviewId, controller.signal)
      .then(result => {
        if (!controller.signal.aborted) {
          setData(result);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setError(
            "Unable to load interview integrity records."
          );
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [interviewId, revision]);

  const counts = data?.summary.events ?? {};

  const metrics = [
    {
      label: "Tab switches",
      value: counts["tab_hidden"] ?? 0,
      icon: Layers,
    },
    {
      label: "Focus losses",
      value: counts["window_blur"] ?? 0,
      icon: Monitor,
    },
    {
      label: "Fullscreen exits",
      value: counts["fullscreen_exit"] ?? 0,
      icon: Minimize,
    },
    {
      label: "Camera interruptions",
      value: counts["camera_not_ready"] ?? 0,
      icon: CameraOff,
    },
  ];

  const interruptions = metrics.reduce(
    (total, metric) => total + metric.value,
    0
  );

  return (
    <section className="space-y-5 rounded-xl border bg-card p-5">
      <div className="flex items-center gap-2">
        <ShieldCheck className="size-6 text-primary" />

        <h2 className="text-lg font-semibold">
          Interview integrity
        </h2>
      </div>

      <p className="text-sm text-muted-foreground">
        Recorded security observations are separate
        from your technical assessment.
      </p>

      {loading && (
        <p className="text-sm text-muted-foreground">
          Loading security records...
        </p>
      )}

      {error && (
        <div className="space-y-3">
          <p role="alert" className="text-sm text-destructive">
            {error}
          </p>

          <Button
            variant="outline"
            onClick={() => setRevision(n => n + 1)}
          >
            <RefreshCw className="mr-2 size-4" />
            Retry
          </Button>
        </div>
      )}

      {data && !data.timeline.monitoring_observed && (
        <div className="rounded-lg border p-4 text-sm">
          No monitoring record is available for
          this interview. Integrity cannot be assessed.
        </div>
      )}

      {data && data.timeline.monitoring_observed && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {metrics.map(metric => (
              <div
                key={metric.label}
                className="space-y-2 rounded-lg border p-4"
              >
                <metric.icon className="size-5 text-muted-foreground" />

                <p className="text-2xl font-bold">
                  {metric.value}
                </p>

                <p className="text-xs text-muted-foreground">
                  {metric.label}
                </p>
              </div>
            ))}
          </div>

          <div className="flex items-start gap-3 rounded-lg border p-4">
            {interruptions > 0 ? (
              <ShieldAlert className="size-5 shrink-0 text-amber-600" />
            ) : (
              <ShieldCheck className="size-5 shrink-0 text-green-600" />
            )}

            <div>
              <p className="font-medium">
                {interruptions > 0
                  ? "Security interruptions recorded"
                  : "No interruptions recorded"}
              </p>

              <p className="text-sm text-muted-foreground">
                {interruptions} recorded interruption
                signals. A single incident may produce
                multiple signals.
              </p>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="font-semibold">
              Security timeline
            </h3>

            {data.timeline.events.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No security events recorded.
              </p>
            )}

            <div className="max-h-80 space-y-2 overflow-y-auto">
              {data.timeline.events.map(event => (
                <div
                  key={event.id}
                  className="flex items-start gap-3 rounded-lg border p-3"
                >
                  <Clock className="mt-1 size-4 shrink-0 text-muted-foreground" />

                  <div className="min-w-0">
                    <p className="text-sm font-medium">
                      {eventLabels[event.type] ??
                        event.type.replaceAll("_", " ")}
                    </p>

                    <p className="text-xs text-muted-foreground">
                      {new Date(
                        event.timestamp
                      ).toLocaleString()}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {data.timeline.truncated && (
              <p className="text-xs text-muted-foreground">
                Showing the most recent 200 of{" "}
                {data.timeline.total_events} events.
              </p>
            )}
          </div>
        </>
      )}

      <div className="border-t pt-4 text-xs text-muted-foreground">
        Browser and camera observations do not establish
        cheating or confirm personal identity.
        Monitoring failures and legitimate interruptions
        may affect these records. No technical assessment
        marks are deducted automatically.
      </div>
    </section>
  );
}
