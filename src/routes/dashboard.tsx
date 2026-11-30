import { isValidScore, formatSavedScore } from "@/lib/assessment-display";
import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowRight, AudioLines, BarChart3, CalendarDays, CheckCircle2, Clock3, Plus, Sparkles, Target, TrendingUp } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import { useAuth } from "@/contexts/auth-context";
import { useInterviews } from "@/hooks/use-interviews";
import { InterviewDataState } from "@/components/interview-data-state";
import { formatDateTime, statusTone } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/dashboard")({
  head: () => ({ meta: routeMeta("Candidate overview", "View upcoming practice interviews, recent activity, and your assessment performance trends.") }),
  component: DashboardPage,
});



function DashboardPage() {
  const { user } = useAuth();
  const interviewState = useInterviews();
  const { interviews, hasLoaded } = interviewState;
  const completed = interviews
    .filter((interview) => interview.status === "completed")
    .sort((a, b) =>
      Date.parse(b.scheduledAt) - Date.parse(a.scheduledAt)
    );

  const upcoming = interviews
    .filter((interview) => interview.status === "scheduled")
    .sort((a, b) =>
      Date.parse(a.scheduledAt) - Date.parse(b.scheduledAt)
    );

  const scored = completed.filter(
    (interview) =>
      isValidScore(interview.score)
  );

  const average = scored.length
    ? Math.round(
        scored.reduce(
          (sum, interview) => sum + (interview.score ?? 0),
          0
        ) / scored.length
      )
    : null;

  const latestScore = scored[0]?.score;

  const trendData = [...scored]
    .reverse()
    .map((interview, index) => ({
      session: String(index + 1),
      score: interview.score ?? 0,
    }));

  const previousScore = scored[1]?.score;

  const direction =
    latestScore === undefined || previousScore === undefined
      ? "Not enough data"
      : latestScore > previousScore
        ? "Improving"
        : latestScore < previousScore
          ? "Needs practice"
          : "Stable";



  return <AppShell title="Overview" description="Your interview preparation, all in one place" action={<Button asChild size="sm" className="hidden gap-1.5 sm:inline-flex"><Link to="/schedule"><Plus className="size-4" />Schedule interview</Link></Button>}>
    <PageTitle title={`Welcome, ${user?.name.split(" ")[0] ?? "there"}.`} description="A little practice today can make a big difference tomorrow." action={<Button asChild className="gap-2 sm:hidden"><Link to="/schedule"><Plus className="size-4" />Schedule interview</Link></Button>} />
    <InterviewDataState {...interviewState} />
    {hasLoaded && (<>
    <div className="mb-6 flex items-start gap-3 border border-info/25 bg-info/5 px-4 py-3"><div className="grid size-8 shrink-0 place-items-center rounded-md bg-info/10 text-info"><Sparkles className="size-4" /></div><div className="min-w-0"><p className="text-xs font-semibold">Personal practice workspace</p><p className="mt-1 text-xs leading-5 text-muted-foreground">Your interview sessions and AI assessments are saved to your account.</p></div></div>

    <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4" aria-label="Interview statistics">
      <Metric icon={CheckCircle2} label="Interviews completed" value={completed.length.toString().padStart(2, "0")} detail="Practice sessions" tone="success" />
      <Metric icon={CalendarDays} label="Scheduled interviews" value={upcoming.length.toString().padStart(2, "0")} detail="Ready when you are" tone="info" />
      <Metric icon={Target} label="Average legacy score" value={average === null ? "—" : `${average}/100`} detail={`Based on ${scored.length} numerical reports`} tone="primary" />
      <Metric icon={TrendingUp} label="Latest legacy score" value={latestScore === undefined ? "—" : `${latestScore}/100`} detail="Most recent numerical report" tone="warning" />
    </section>

    <div className="mt-7 grid gap-5 xl:grid-cols-[1.35fr_0.9fr]">
      <section className="border border-border bg-card">
        <div className="flex items-center justify-between border-b border-border px-5 py-4"><div><h2 className="text-sm font-semibold">Performance trend</h2><p className="mt-1 text-xs text-muted-foreground">Legacy numerical scores only; provisional ranges excluded</p></div><Badge variant="outline" className="gap-1.5"><TrendingUp className="size-3" />{direction}</Badge></div>
        <div className="h-[260px] px-3 pb-3 pt-5 sm:px-5">{trendData.length === 0 ? (
      <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
        No numerical assessment scores available.
      </div>
    ) : (
      <ResponsiveContainer width="100%" height="100%"><LineChart data={trendData} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}><CartesianGrid stroke="var(--border)" strokeDasharray="4 4" vertical={false} /><XAxis dataKey="session" tickLine={false} axisLine={false} tick={{ fill: "var(--muted-foreground)", fontSize: 11 }} tickFormatter={(value) => `Session ${value}`} /><YAxis domain={[0, 100]} tickLine={false} axisLine={false} tick={{ fill: "var(--muted-foreground)", fontSize: 11 }} /><Tooltip contentStyle={{ border: "1px solid var(--border)", borderRadius: 6, background: "var(--card)", color: "var(--foreground)", fontSize: 12 }} formatter={(value) => [`${value}/100`, "Score"]} labelFormatter={(label) => `Session ${label}`} /><Line type="monotone" dataKey="score" stroke="var(--primary)" strokeWidth={2.5} dot={{ r: 4, fill: "var(--primary)", strokeWidth: 2, stroke: "var(--card)" }} activeDot={{ r: 6 }} /></LineChart></ResponsiveContainer>)}</div>
      </section>
      <section className="border border-border bg-card">
        <div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">Assessment overview</h2><p className="mt-1 text-xs text-muted-foreground">Based on your saved interviews</p></div>
        <div className="space-y-5 p-5">
      {[
        {
          name: "Total interviews",
          value: interviews.length,
        },
        {
          name: "Completed interviews",
          value: completed.length,
        },
        {
          name: "Numerical assessments",
          value: scored.length,
        },
        {
          name: "Completed without exact score",
          value: completed.length - scored.length,
        },
        {
          name: "Cancelled interviews",
          value: interviews.filter(
            (item) => item.status === "cancelled"
          ).length,
        },
      ].map((item) => (
        <div
          key={item.name}
          className="flex items-center justify-between border-b border-border pb-3 text-sm"
        >
          <span className="text-muted-foreground">
            {item.name}
          </span>
          <span className="font-semibold">
            {item.value}
          </span>
        </div>
      ))}
    </div>
    <div className="border-t border-border px-5 py-3"><Button asChild variant="ghost" size="sm" className="h-8 gap-1.5 px-0 text-primary"><Link to="/history">View interview reports<ArrowRight className="size-3.5" /></Link></Button></div>
      </section>
    </div>

    <div className="mt-7 grid gap-5 xl:grid-cols-[1.35fr_0.9fr]">
      <section className="border border-border bg-card">
        <div className="flex items-center justify-between border-b border-border px-5 py-4"><div><h2 className="text-sm font-semibold">Scheduled interviews</h2><p className="mt-1 text-xs text-muted-foreground">Your scheduled and unfinished practice sessions</p></div><Button asChild variant="ghost" size="sm" className="h-8 gap-1 px-2"><Link to="/interviews">View all<ArrowRight className="size-3.5" /></Link></Button></div>
        <div className="divide-y divide-border">{upcoming.length === 0 ? <div className="p-6 text-center"><CalendarDays className="mx-auto size-6 text-muted-foreground" /><p className="mt-2 text-sm font-medium">No sessions scheduled</p><Button asChild variant="link" className="mt-1"><Link to="/schedule">Schedule a practice interview</Link></Button></div> : upcoming.slice(0, 2).map((interview) => <div key={interview.id} className="flex flex-wrap items-center justify-between gap-4 px-5 py-4"><div className="flex min-w-[220px] items-center gap-3"><div className="grid size-10 shrink-0 place-items-center rounded-md bg-secondary text-secondary-foreground"><AudioLines className="size-[18px]" /></div><div><p className="text-sm font-semibold">{interview.role}</p><p className="mt-1 text-xs text-muted-foreground">{interview.type} · {interview.difficulty} · {interview.duration} min</p><p className="mt-1.5 flex items-center gap-1.5 text-xs text-muted-foreground"><Clock3 className="size-3.5" />{formatDateTime(interview.scheduledAt)}</p></div></div><div className="flex items-center gap-2"><Badge variant="outline" className={statusTone(interview.status)}>Scheduled</Badge><Button asChild size="sm" variant="outline"><Link to="/prep/$interviewId" params={{ interviewId: interview.id }}>Prepare</Link></Button></div></div>)}</div>
      </section>
      <section className="border border-border bg-card">
        <div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">Recent activity</h2><p className="mt-1 text-xs text-muted-foreground">A look back at your preparation</p></div>
        <div className="divide-y divide-border">{completed.slice(0, 3).map((interview) => <Link key={interview.id} to="/reports/$interviewId" params={{ interviewId: interview.id }} className="flex items-center justify-between gap-3 px-5 py-4 transition-colors hover:bg-muted/40"><div className="flex items-center gap-3"><span className="grid size-9 place-items-center rounded-md bg-success/10 text-success"><BarChart3 className="size-4" /></span><div><p className="text-xs font-semibold">{interview.role}</p><p className="mt-1 text-[11px] text-muted-foreground">Assessment report · {formatSavedScore(interview.score)}</p></div></div><span className="text-[11px] text-muted-foreground">{isValidScore(interview.score) ? interview.score : "—"}</span></Link>)}<Link to="/history" className="flex items-center justify-between px-5 py-3 text-xs font-medium text-primary hover:bg-muted/40">Browse interview history<ArrowRight className="size-3.5" /></Link></div>
      </section>
    </div>
    </>)}
  </AppShell>;
}

function Metric({ icon: Icon, label, value, detail, tone }: { icon: typeof Target; label: string; value: string; detail: string; tone: "success" | "info" | "primary" | "warning" }) {
  const toneClass = { success: "bg-success/10 text-success", info: "bg-info/10 text-info", primary: "bg-primary/10 text-primary", warning: "bg-warning/15 text-warning-foreground" }[tone];
  return <article className="border border-border bg-card p-4 sm:p-5"><div className="flex items-start justify-between gap-2"><div><p className="text-xs font-medium text-muted-foreground">{label}</p><p className="mt-3 text-[28px] font-semibold leading-none">{value}</p></div><span className={`grid size-9 place-items-center rounded-md ${toneClass}`}><Icon className="size-[18px]" /></span></div><p className="mt-3 text-[11px] text-muted-foreground">{detail}</p></article>;
}