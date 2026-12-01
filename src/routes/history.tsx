import { formatSavedScore } from "@/lib/assessment-display";
import { ResponsiveTable } from "@/components/responsive-table";
import { useMemo, useState } from "react";
import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowUpRight, BarChart3, CalendarDays, Search, TrendingUp } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useInterviews } from "@/hooks/use-interviews";
import { InterviewDataState } from "@/components/interview-data-state";
import { formatDate, statusLabel, statusTone } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/history")({
  head: () => ({ meta: routeMeta("Interview history", "Compare previous practice sessions, assessment scores, and reports in your InterviewAI history.") }),
  component: HistoryPage,
});

function HistoryPage() {
  const interviewState = useInterviews();
  const { interviews, hasLoaded } = interviewState;
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("all");
  const [type, setType] = useState("all");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const completed = interviews.filter((item) => item.status === "completed").sort((a, b) => new Date(b.scheduledAt).getTime() - new Date(a.scheduledAt).getTime());
  const roles = [...new Set(completed.map((item) => item.role))];
  const types = [...new Set(completed.map((item) => item.type))];
  const visible = useMemo(() => completed.filter((item) => {
    const matchesSearch = `${item.role} ${item.type}`
      .toLowerCase()
      .includes(query.trim().toLowerCase());

    const date = new Date(item.scheduledAt);
    const localDate = [
      date.getFullYear(),
      String(date.getMonth() + 1).padStart(2, "0"),
      String(date.getDate()).padStart(2, "0"),
    ].join("-");

    return matchesSearch
      && (role === "all" || item.role === role)
      && (type === "all" || item.type === type)
      && (!fromDate || localDate >= fromDate)
      && (!toDate || localDate <= toDate);
  }), [completed, query, role, type, fromDate, toDate]);

  const scored = completed.flatMap((item) =>
    typeof item.score === "number"
      && Number.isFinite(item.score)
      && item.score >= 0
      && item.score <= 100
      ? [{ ...item, score: item.score }]
      : []
  );

  const average = scored.length
    ? Math.round(
        scored.reduce((sum, item) => sum + item.score, 0)
        / scored.length
      )
    : null;

  const best = scored.length
    ? Math.max(...scored.map((item) => item.score))
    : null;

  const chartData = [...scored].reverse().map((item, index) => ({
    name: `Session ${index + 1}`,
    score: item.score,
  }));

  const latest = scored[0];
  const previous = scored[1];

  const direction = !latest || !previous
    ? "Insufficient data"
    : latest.score > previous.score
      ? "Improving"
      : latest.score < previous.score
        ? "Declining"
        : "Stable";

  const cancelled = interviews.filter(
    (item) => item.status === "cancelled"
  ).length;

  const completionRate = interviews.length
    ? Math.round(completed.length / interviews.length * 100)
    : null;

  return <AppShell title="Interview history" description="A record of practice sessions and progress">
    <PageTitle title="Interview history" description="Look back, compare, and find your next learning opportunity." />
    <InterviewDataState {...interviewState} />
    {hasLoaded && (<>
    <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <HistoryStat
        label="Total interviews"
        value={`${interviews.length}`}
        icon={CalendarDays}
      />
      <HistoryStat
        label="Completed sessions"
        value={`${completed.length}`}
        icon={CalendarDays}
      />
      <HistoryStat
        label="Average legacy score"
        value={average === null ? "—" : `${average}/100`}
        icon={BarChart3}
      />
      <HistoryStat
        label="Best legacy score"
        value={best === null ? "—" : `${best}/100`}
        icon={BarChart3}
      />
      <HistoryStat
        label="Cancelled interviews"
        value={`${cancelled}`}
        icon={CalendarDays}
      />
      <HistoryStat
        label="Completion rate"
        value={completionRate === null ? "—" : `${completionRate}%`}
        icon={TrendingUp}
      />
    </div>

    <div className="mb-6">
      <HistoryStat
        label="Recent direction (last two scored sessions)"
        value={direction}
        icon={TrendingUp}
      />
    </div>

    <section className="mb-6 border border-border bg-card"><div className="flex items-center justify-between border-b border-border px-5 py-4"><div><h2 className="text-sm font-semibold">Score comparison</h2><p className="mt-1 text-xs text-muted-foreground">Legacy numerical scores only; provisional ranges excluded</p></div><Badge variant="outline">Saved assessments</Badge></div><div className="h-[250px] px-3 py-4 sm:px-5">{chartData.length === 0 ? (
      <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
        No numerical assessment scores available.
      </div>
    ) : (
      <ResponsiveContainer width="100%" height="100%"><LineChart data={chartData} margin={{ top: 8, right: 12, left: -15, bottom: 0 }}><CartesianGrid stroke="var(--border)" strokeDasharray="4 4" vertical={false} /><XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "var(--muted-foreground)", fontSize: 11 }} /><YAxis domain={[0, 100]} tickLine={false} axisLine={false} tick={{ fill: "var(--muted-foreground)", fontSize: 11 }} /><Tooltip contentStyle={{ border: "1px solid var(--border)", borderRadius: 6, background: "var(--card)", color: "var(--foreground)", fontSize: 12 }} formatter={(value) => [`${value}/100`, "Score"]} /><Line type="monotone" dataKey="score" stroke="var(--primary)" strokeWidth={2.5} dot={{ r: 4, fill: "var(--primary)", stroke: "var(--card)", strokeWidth: 2 }} /></LineChart></ResponsiveContainer>)}</div></section>
    <section className="border border-border bg-card"><div className="flex flex-col gap-3 border-b border-border p-4 sm:flex-row sm:items-center sm:justify-between sm:px-5"><div><h2 className="text-sm font-semibold">Completed interviews</h2><p className="mt-1 text-xs text-muted-foreground">Filter by role, type, or date range</p></div><div className="flex flex-col gap-2 sm:flex-row"><div className="relative"><Search className="absolute left-3 top-2.5 size-4 text-muted-foreground" /><Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search history" className="pl-9 sm:w-[180px]" aria-label="Search interview history" /></div><select value={role} onChange={(event) => setRole(event.target.value)} className="h-10 border border-input bg-background px-3 text-sm"><option value="all">All roles</option>{roles.map((item) => <option key={item}>{item}</option>)}</select><select value={type} onChange={(event) => setType(event.target.value)} className="h-10 border border-input bg-background px-3 text-sm"><option value="all">All types</option>{types.map((item) => <option key={item}>{item}</option>)}</select></div></div>
      <div className="flex flex-wrap items-end gap-3 border-b border-border p-4 sm:px-5">
      <label className="space-y-1 text-xs text-muted-foreground">
        <span>From date</span>
        <Input
          type="date"
          value={fromDate}
          onChange={(event) => setFromDate(event.target.value)}
        />
      </label>
      <label className="space-y-1 text-xs text-muted-foreground">
        <span>To date</span>
        <Input
          type="date"
          value={toDate}
          onChange={(event) => setToDate(event.target.value)}
        />
      </label>
      <Button
        variant="outline"
        size="sm"
        onClick={() => {
          setQuery("");
          setRole("all");
          setType("all");
          setFromDate("");
          setToDate("");
        }}
      >
        Clear filters
      </Button>
    </div>

    {fromDate && toDate && fromDate > toDate && (
      <p role="alert" className="p-4 text-sm text-destructive">
        The end date must not be earlier than the start date.
      </p>
    )}

    {visible.length === 0 ? <div className="px-5 py-12 text-center text-sm text-muted-foreground">{completed.length === 0
      ? "No completed interviews yet. Complete your first AI interview to view your history."
      : "No completed sessions match those filters."}</div> : <ResponsiveTable label="Interview history">
<table className="w-full min-w-[680px] border-collapse text-left"><thead><tr className="border-b border-border text-[11px] font-medium text-muted-foreground"><th className="px-5 py-3">Interview</th><th className="px-4 py-3">Date</th><th className="px-4 py-3">Type</th><th className="px-4 py-3">Score</th><th className="px-4 py-3">Status</th><th className="px-5 py-3 text-right">Report</th></tr></thead><tbody>{visible.map((item) => <tr key={item.id} className="border-b border-border last:border-0 hover:bg-muted/30"><td className="px-5 py-4"><p className="text-xs font-semibold">{item.role}</p><p className="mt-1 text-[11px] text-muted-foreground">{item.difficulty} · {item.duration} min</p></td><td className="px-4 py-4 text-xs text-muted-foreground">{formatDate(item.scheduledAt)}</td><td className="px-4 py-4 text-xs">{item.type}</td><td className="px-4 py-4 text-xs font-semibold">{formatSavedScore(item.score)}</td><td className="px-4 py-4"><Badge variant="outline" className={statusTone(item.status)}>{statusLabel(item.status)}</Badge></td><td className="px-5 py-4 text-right"><Button asChild variant="ghost" size="sm" className="h-8 gap-1.5 text-primary"><Link to="/reports/$interviewId" params={{ interviewId: item.id }}>View<ArrowUpRight className="size-3.5" /></Link></Button></td></tr>)}</tbody></table>
</ResponsiveTable>}
    </section>
    </>)}
  </AppShell>;
}

function HistoryStat({ label, value, icon: Icon }: { label: string; value: string; icon: typeof CalendarDays }) {
  return <div className="flex items-center gap-3 rounded-xl border border-border bg-card p-4"><span className="grid size-10 place-items-center rounded-md bg-secondary text-secondary-foreground"><Icon className="size-[18px]" /></span><div><p className="text-[11px] text-muted-foreground">{label}</p><p className="mt-1 text-sm font-semibold">{value}</p></div></div>;
}