import { useEffect, useMemo, useState } from "react";
import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowDownToLine, ArrowLeft, ArrowRight, BadgeCheck, BookOpenCheck, CalendarDays, CheckCircle2, ChevronDown, Lightbulb, Printer, Sparkles, Target, TrendingUp } from "lucide-react";
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { useInterviews } from "@/hooks/use-interviews";
import { formatDate } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";
import { reportService } from "@/services/mock-store";
import type { InterviewMessage } from "@/types/interview-ai";

export const Route = createFileRoute("/reports/$interviewId")({
  head: () => ({ meta: routeMeta("Practice assessment report", "Review a demonstration interview score, skill breakdown, strengths, and recommended next steps.") }),
  component: ReportPage,
});

function ReportPage() {
  const { interviewId } = Route.useParams();
  const interviews = useInterviews();
  const interview = interviews.find((item) => item.id === interviewId);
  const report = reportService.get(interviewId);
  const [transcript, setTranscript] = useState<InterviewMessage[]>([]);
  useEffect(() => setTranscript(reportService.getTranscript(interviewId)), [interviewId]);

  const radarData = useMemo(() => [
    { skill: "Technical", score: report.technicalKnowledge },
    { skill: "Correctness", score: report.correctness },
    { skill: "Problem solving", score: report.problemSolving },
    { skill: "Communication", score: report.communication },
    { skill: "Relevance", score: report.relevance },
  ], [report]);

  if (!interview && interviews.length === 0) return <AppShell title="Assessment report"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">Preparing your report…</div></AppShell>;
  if (!interview) return <AppShell title="Assessment report"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center"><h1 className="text-lg font-semibold">Report not found</h1><p className="mt-2 text-sm text-muted-foreground">This interview may not have a report yet.</p><Button asChild className="mt-4"><Link to="/history">Return to history</Link></Button></div></AppShell>;

  return <AppShell title="Assessment report" description="Demonstration feedback for your practice session" action={<Button variant="outline" size="sm" className="hidden gap-1.5 sm:inline-flex print:hidden" onClick={() => window.print()}><Printer className="size-3.5" />Print report</Button>}>
    <div className="print:hidden"><PageTitle title="Performance report" description="A reflective summary to support your next practice session." action={<Button variant="outline" size="sm" className="gap-1.5 sm:hidden" onClick={() => window.print()}><Printer className="size-3.5" />Print</Button>} /></div>
    <div className="mb-5 flex items-start gap-3 border border-warning/30 bg-warning/10 px-4 py-3"><span className="grid size-8 shrink-0 place-items-center rounded-md bg-warning/20 text-warning-foreground"><Sparkles className="size-4" /></span><div><p className="text-xs font-semibold">Sample assessment · Demonstration data</p><p className="mt-1 text-xs leading-5 text-muted-foreground">Scores and feedback are illustrative and are not generated from your answers. They are not hiring recommendations.</p></div></div>

    <section className="grid gap-5 lg:grid-cols-[minmax(0,0.82fr)_minmax(0,1.18fr)]">
      <article className="border border-border bg-card p-5 sm:p-6"><div className="flex items-start justify-between gap-3"><div><p className="text-xs text-muted-foreground">Overall assessment</p><h2 className="mt-2 text-[42px] font-semibold leading-none">{report.overallScore}<span className="text-base font-medium text-muted-foreground"> / 100</span></h2></div><span className="grid size-10 place-items-center rounded-md bg-success/10 text-success"><BadgeCheck className="size-5" /></span></div><div className="mt-5"><Progress value={report.overallScore} className="h-2" /><div className="mt-2 flex justify-between text-[10px] text-muted-foreground"><span>Needs practice</span><span>Strong foundation</span></div></div><div className="mt-6 grid grid-cols-2 gap-3 border-t border-border pt-5"><InfoMetric icon={CalendarDays} label="Interview date" value={formatDate(interview.scheduledAt)} /><InfoMetric icon={BookOpenCheck} label="Questions answered" value={`${interview.questionsAnswered ?? 4}`} /><InfoMetric icon={Target} label="Role" value={interview.role} /><InfoMetric icon={TrendingUp} label="Duration" value={`${interview.duration} min`} /></div></article>
      <article className="border border-border bg-card"><div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">Skill assessment</h2><p className="mt-1 text-xs text-muted-foreground">Illustrative scores across five practice areas</p></div><div className="grid items-center gap-2 p-4 sm:grid-cols-[1fr_0.85fr] sm:p-5"><div className="h-[270px]"><ResponsiveContainer width="100%" height="100%"><RadarChart data={radarData} outerRadius="72%"><PolarGrid stroke="var(--border)" /><PolarAngleAxis dataKey="skill" tick={{ fill: "var(--muted-foreground)", fontSize: 10 }} /><PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} axisLine={false} /><Radar dataKey="score" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.2} strokeWidth={2} /><Tooltip contentStyle={{ border: "1px solid var(--border)", borderRadius: 6, background: "var(--card)", color: "var(--foreground)", fontSize: 12 }} formatter={(value) => [`${value}/100`, "Sample score"]} /></RadarChart></ResponsiveContainer></div><div className="space-y-3">{radarData.map((item) => <div key={item.skill} className="flex items-center justify-between gap-3 border-b border-border pb-2.5 last:border-0"><span className="text-[11px] text-muted-foreground">{item.skill}</span><span className="text-xs font-semibold">{item.score}</span></div>)}</div></div></article>
    </section>

    <section className="mt-5 grid gap-5 lg:grid-cols-2">
      <ReportList title="Strengths to build on" icon={CheckCircle2} tone="success" items={report.strengths} />
      <ReportList title="Areas to practice" icon={Target} tone="warning" items={report.improvements} />
    </section>
    <section className="mt-5 border border-border bg-card"><div className="border-b border-border px-5 py-4"><div className="flex items-center gap-2"><Lightbulb className="size-4 text-primary" /><h2 className="text-sm font-semibold">Recommended next steps</h2></div><p className="mt-1 text-xs text-muted-foreground">Simple ideas for your next practice round</p></div><div className="grid gap-3 p-5 sm:grid-cols-2">{report.recommendations.map((recommendation, index) => <div key={recommendation} className="flex items-start gap-3 border border-border p-4"><span className="grid size-7 shrink-0 place-items-center rounded-full bg-primary/10 text-[11px] font-semibold text-primary">{index + 1}</span><p className="text-xs leading-5 text-muted-foreground">{recommendation}</p></div>)}</div></section>

    <section className="mt-5 border border-border bg-card"><details><summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4"><span><span className="block text-sm font-semibold">Question-by-question review</span><span className="mt-1 block text-xs text-muted-foreground">Open your demonstration transcript</span></span><ChevronDown className="size-4 text-muted-foreground" /></summary><div className="space-y-4 border-t border-border p-5">{transcript.filter((item) => item.speaker === "interviewer").length === 0 ? <p className="text-sm text-muted-foreground">No transcript was saved for this practice session.</p> : transcript.filter((item) => item.speaker === "interviewer").map((question, index) => { const candidate = transcript.find((item) => item.speaker === "candidate" && item.id.includes(`answer-${index + 1}`)); return <article key={question.id} className="border border-border"><div className="flex items-start gap-3 bg-muted/40 p-4"><span className="grid size-7 shrink-0 place-items-center rounded-md bg-primary/10 text-[11px] font-semibold text-primary">{index + 1}</span><div><p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">Question</p><p className="mt-1 text-xs leading-5">{question.text}</p></div></div><div className="p-4"><p className="text-[10px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">Your response</p><p className="mt-1 text-xs leading-5 text-muted-foreground">{candidate?.text ?? "No text response saved for this question."}</p><div className="mt-3 flex items-center justify-between border-t border-border pt-3"><span className="text-[10px] text-muted-foreground">Demo feedback: sample evaluation</span><Badge variant="outline" className="border-info/20 bg-info/5 text-info">{78 + (index * 3) % 12}/100</Badge></div></div></article>; })}</div></details></section>

    <div className="mt-6 flex flex-wrap items-center justify-between gap-3 print:hidden"><Button asChild variant="ghost" className="gap-1.5"><Link to="/history"><ArrowLeft className="size-4" />Back to history</Link></Button><Button asChild className="gap-2"><Link to="/schedule">Schedule another interview<ArrowRight className="size-4" /></Link></Button></div>
  </AppShell>;
}

function InfoMetric({ label, value, icon: Icon }: { label: string; value: string; icon: typeof CalendarDays }) {
  return <div className="flex min-w-0 items-center gap-2.5"><span className="grid size-8 shrink-0 place-items-center rounded-md bg-secondary text-secondary-foreground"><Icon className="size-3.5" /></span><div className="min-w-0"><p className="text-[10px] text-muted-foreground">{label}</p><p className="mt-0.5 truncate text-xs font-medium">{value}</p></div></div>;
}

function ReportList({ title, icon: Icon, tone, items }: { title: string; icon: typeof CheckCircle2; tone: "success" | "warning"; items: string[] }) {
  return <article className="border border-border bg-card"><div className="flex items-center gap-2 border-b border-border px-5 py-4"><span className={`grid size-8 place-items-center rounded-md ${tone === "success" ? "bg-success/10 text-success" : "bg-warning/15 text-warning-foreground"}`}><Icon className="size-4" /></span><h2 className="text-sm font-semibold">{title}</h2></div><ul className="space-y-3 p-5">{items.map((item) => <li key={item} className="flex items-start gap-2.5 text-xs leading-5 text-muted-foreground"><CheckCircle2 className={`mt-0.5 size-3.5 shrink-0 ${tone === "success" ? "text-success" : "text-warning-foreground"}`} />{item}</li>)}</ul></article>;
}