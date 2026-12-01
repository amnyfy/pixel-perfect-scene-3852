import { Link, createFileRoute } from "@tanstack/react-router";
import {
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Plus,
  Target,
  BarChart3,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { AppShell } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { useInterviews } from "@/hooks/use-interviews";
import { InterviewDataState } from "@/components/interview-data-state";
import { formatDateTime, statusTone } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";
import { formatSavedScore, isValidScore } from "@/lib/assessment-display";

import {
  DashboardHero,
  DashboardPanel,
  DashboardEmptyState,
  MetricCard,
} from "@/components/dashboard/premium-dashboard";

export const Route = createFileRoute("/dashboard")({
  head: () => ({
    meta: routeMeta(
      "Candidate overview",
      "Manage your AI interview preparation and review your progress."
    ),
  }),
  component: DashboardPage,
});

function DashboardPage() {
  const { user } = useAuth();
  const interviewState = useInterviews();
  const { interviews, hasLoaded } = interviewState;

  const completed = interviews
    .filter((item) => item.status === "completed")
    .sort(
      (a, b) =>
        Date.parse(b.scheduledAt) - Date.parse(a.scheduledAt)
    );

  const scheduled = interviews
    .filter((item) => item.status === "scheduled")
    .sort(
      (a, b) =>
        Date.parse(a.scheduledAt) - Date.parse(b.scheduledAt)
    );

  const scored = completed.flatMap((item) =>
    typeof item.score === "number" && isValidScore(item.score)
      ? [{ ...item, score: item.score }]
      : []
  );

  const average = scored.length
    ? Math.round(
        scored.reduce((sum, item) => sum + item.score, 0) /
          scored.length
      )
    : null;

  const trendData = [...scored].reverse().map((item, index) => ({
    session: String(index + 1),
    score: item.score,
  }));

  const next = scheduled.find((item) => item.startedAt)
    ?? scheduled[0];

  const firstName = user?.name.trim().split(/\s+/)[0];

  return (
    <AppShell
      title="Overview"
      description="Your interview preparation workspace"
    >
      <div className="dashboard-workspace">
        <DashboardHero
          title={firstName ? `Welcome back, ${firstName}` : "Welcome to InterviewAI"}
          description="Prepare for your next opportunity with personalized AI interviews, structured assessments and focused practice."
          action={
            <>
              <Button asChild className="gap-2">
                <Link to="/schedule">
                  <Plus className="size-4" />
                  Schedule interview
                </Link>
              </Button>
              <Button asChild variant="outline">
                <Link to="/interviews">My interviews</Link>
              </Button>
            </>
          }
        />

        <InterviewDataState {...interviewState} />

        {hasLoaded && (
          <>
            <div className="dashboard-metrics">
              <MetricCard
                label="Total interviews"
                value={interviews.length}
                description="All saved sessions"
                icon={ClipboardList}
              />
              <MetricCard
                label="Completed"
                value={completed.length}
                description="Finished practice sessions"
                icon={CheckCircle2}
              />
              <MetricCard
                label="Open sessions"
                value={scheduled.length}
                description="Scheduled or in progress"
                icon={CalendarDays}
              />
              <MetricCard
                label="Legacy average score"
                value={average === null ? "—" : `${average}%`}
                description={`${scored.length} numerical assessments`}
                icon={Target}
              />
            </div>

            <div className="grid min-w-0 gap-5 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
              <DashboardPanel
                title="Performance trend"
                description="Historical numerical assessments"
              >
                {trendData.length >= 2 ? (
                  <div className="h-64 min-w-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={trendData}>
                        <CartesianGrid
                          stroke="var(--border)"
                          strokeDasharray="3 3"
                          vertical={false}
                        />
                        <XAxis dataKey="session" />
                        <YAxis domain={[0, 100]} />
                        <Tooltip />
                        <Line
                          type="linear"
                          dataKey="score"
                          name="Legacy score"
                          stroke="var(--primary)"
                          strokeWidth={2.5}
                          isAnimationActive={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <DashboardEmptyState
                    icon={BarChart3}
                    title="Not enough numerical assessments"
                    description="Your provisional AI assessments remain available in individual reports and are not converted into exact scores."
                  />
                )}
                <p className="mt-3 text-xs text-muted-foreground">
                  Provisional assessment ranges are excluded from this chart.
                </p>
              </DashboardPanel>

              <DashboardPanel
                title={next?.startedAt ? "Resume your interview" : "Next open interview"}
                description="Continue your preparation"
              >
                {next ? (
                  <div className="space-y-4">
                    <div className="dashboard-metric-icon">
                      <CalendarDays className="size-5" />
                    </div>
                    <h3 className="break-words text-lg font-semibold">
                      {next.role}
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      {next.type} · {next.difficulty} · {next.duration} min
                    </p>
                    <p className="text-sm">
                      {formatDateTime(next.scheduledAt)}
                    </p>
                    <Button asChild className="w-full gap-2">
                      {next.startedAt ? (
                        <Link
                          to="/interview/$interviewId"
                          params={{ interviewId: next.id }}
                        >
                          Resume interview
                          <ArrowRight className="size-4" />
                        </Link>
                      ) : (
                        <Link
                          to="/prep/$interviewId"
                          params={{ interviewId: next.id }}
                        >
                          Prepare interview
                          <ArrowRight className="size-4" />
                        </Link>
                      )}
                    </Button>
                  </div>
                ) : (
                  <DashboardEmptyState
                    icon={CalendarDays}
                    title="No open interviews"
                    description="Schedule your next practice session whenever you are ready."
                    action={
                      <Button asChild variant="outline">
                        <Link to="/schedule">Schedule interview</Link>
                      </Button>
                    }
                  />
                )}
              </DashboardPanel>
            </div>

            <DashboardPanel
              title="Recent assessments"
              description="Review your completed practice interviews"
              action={
                <Button asChild variant="ghost" size="sm">
                  <Link to="/history">
                    View history
                    <ArrowRight className="ml-2 size-4" />
                  </Link>
                </Button>
              }
            >
              {completed.length ? (
                <div className="space-y-3">
                  {completed.slice(0, 5).map((item) => (
                    <div
                      key={item.id}
                      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border p-4"
                    >
                      <div className="min-w-0 flex-1">
                        <p className="break-words font-medium">
                          {item.role}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {item.type} · {formatDateTime(item.scheduledAt)}
                        </p>
                      </div>
                      <Badge variant="outline">
                        {formatSavedScore(item.score)}
                      </Badge>
                      <Button asChild variant="outline" size="sm">
                        <Link
                          to="/reports/$interviewId"
                          params={{ interviewId: item.id }}
                        >
                          View report
                        </Link>
                      </Button>
                    </div>
                  ))}
                </div>
              ) : (
                <DashboardEmptyState
                  icon={ClipboardList}
                  title="Your reports will appear here"
                  description="Complete your first AI interview to receive an assessment."
                />
              )}
            </DashboardPanel>
          </>
        )}
      </div>
    </AppShell>
  );
}
