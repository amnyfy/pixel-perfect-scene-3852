import { useEffect, useState } from "react";

import {
  ShieldCheck,
  Layers,
  Monitor,
  WifiOff,
  RefreshCw,
  Clock,
} from "lucide-react";

import { Button } from "@/components/ui/button";

import {
  integrityService,
} from "@/services/integrity-service";

import {
  observationSource,
  sourceLabels,
  integrityEventLabel,
  summarizeIntegrity,
} from "@/lib/integrity-policy";

type ReportData = Awaited<
  ReturnType<typeof integrityService.get>
>;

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
        if (!controller.signal.aborted)
          setData(result);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setError(
            "Unable to load interview integrity records."
          );
      })
      .finally(() => {
        if (!controller.signal.aborted)
          setLoading(false);
      });

    return () => controller.abort();
  }, [interviewId, revision]);

  const summary = summarizeIntegrity(
    data?.summary.events ?? {}
  );

  const metrics = [
    {
      label: "Browser observations",
      value: summary.browserObservations,
      icon: Layers,
    },
    {
      label: "Heartbeat interruptions",
      value: summary.heartbeatTransitions,
      icon: Monitor,
    },
    {
      label: "Connection interruptions",
      value: summary.connectionInterruptions,
      icon: WifiOff,
    },
    {
      label: "Security restorations",
      value: summary.securityRestorations,
      icon: RefreshCw,
    },
  ];

  return (
    <section className="space-y-5 rounded-xl border bg-card p-5">
      <div className="flex items-center gap-2">
        <ShieldCheck className="size-6 text-primary" />

        <h2 className="text-lg font-semibold">
          Interview integrity
        </h2>
      </div>

      <p className="text-sm text-muted-foreground">
        Monitoring observations are reported separately
        from your interview performance assessment.
      </p>

      {loading && (
        <p role="status" className="text-sm text-muted-foreground">
          Loading monitoring records...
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

      {data && (
        <>
          <div className="rounded-lg border p-4">
            <p className="font-medium">
              {data.timeline.monitoring_observed
                ? "Monitoring observations available"
                : "Monitoring coverage not established"}
            </p>

            <p className="mt-1 text-sm text-muted-foreground">
              {data.timeline.monitoring_observed
                ? "Monitoring was observed during the interview. Continuous coverage is not guaranteed."
                : "Available records do not establish active interview monitoring."}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {metrics.map(metric => (
              <div
                key={metric.label}
                className="space-y-2 rounded-lg border p-4"
              >
                <metric.icon className="size-5 text-muted-foreground" />

                <p className="text-2xl font-bold tabular-nums">
                  {metric.value}
                </p>

                <p className="text-xs text-muted-foreground">
                  {metric.label}
                </p>
              </div>
            ))}
          </div>

          <div className="rounded-lg border p-4 text-sm">
            <p className="font-medium">
              {summary.totalObservations} recorded observations
            </p>

            <p className="mt-1 text-muted-foreground">
              Counts represent recorded signals, not
              unique incidents. Browser and heartbeat
              observations may describe the same interruption.
            </p>

            {summary.otherObservations > 0 && (
              <p className="mt-2 text-muted-foreground">
                Other observations: {summary.otherObservations}
              </p>
            )}
          </div>

          <div className="space-y-3">
            <h3 className="font-semibold">
              Security timeline
            </h3>

            {data.timeline.events.length === 0 && (
              <p className="text-sm text-muted-foreground">
                No security events recorded.
                This does not establish uninterrupted monitoring.
              </p>
            )}

            <div className="max-h-96 space-y-2 overflow-y-auto">
              {data.timeline.events.map(event => (
                <div
                  key={event.id}
                  className="flex items-start gap-3 rounded-lg border p-3"
                >
                  <Clock className="mt-1 size-4 shrink-0 text-muted-foreground" />

                  <div className="min-w-0 space-y-1">
                    <p className="text-sm font-medium">
                      {integrityEventLabel(event.type)}
                    </p>

                    <p className="text-xs text-muted-foreground">
                      {sourceLabels[
                        observationSource(event.type)
                      ]}
                    </p>

                    <p className="text-xs text-muted-foreground">
                      Recorded: {new Date(
                        event.timestamp
                      ).toLocaleString()}
                    </p>
                  </div>
                </div>
              ))}
            </div>

            {data.timeline.truncated && (
              <p className="text-xs text-muted-foreground">
                Showing the most recent{" "}
                {data.timeline.events.length} of{" "}
                {data.timeline.total_events} observations.
              </p>
            )}
          </div>
        </>
      )}

      <div className="space-y-2 border-t pt-4 text-xs text-muted-foreground">
        <p>
          Browser observations depend on client-reported
          information. Heartbeat observations are recorded
          by the server but may also depend on client state.
        </p>

        <p>
          These records do not establish cheating or
          confirm personal identity. Legitimate interruptions
          and technical failures may affect monitoring.
          No assessment marks are deducted automatically.
        </p>
      </div>
    </section>
  );
}
