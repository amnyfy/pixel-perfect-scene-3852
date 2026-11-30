import { formatSavedScore } from "@/lib/assessment-display";
import { useMemo, useState } from "react";
import { Link, createFileRoute } from "@tanstack/react-router";
import { CalendarClock, CalendarDays, Check, CirclePlay, Clock3, FileText, Search, X } from "lucide-react";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useInterviews } from "@/hooks/use-interviews";
import { InterviewDataState } from "@/components/interview-data-state";
import { formatDateTime, statusLabel, statusTone } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";
import { interviewService } from "@/services/interview-service";
import type { Interview, InterviewStatus } from "@/types/interview-ai";

export const Route = createFileRoute("/interviews")({
  head: () => ({ meta: routeMeta("My interviews", "Search, prepare for, and manage your scheduled InterviewAI practice sessions.") }),
  component: InterviewsPage,
});

const filters: { label: string; value: "all" | InterviewStatus }[] = [
  { label: "All sessions", value: "all" }, { label: "Scheduled", value: "scheduled" },
  { label: "Completed", value: "completed" }, { label: "Cancelled", value: "cancelled" },
];

function InterviewsPage() {
  const interviewState = useInterviews();
  const { interviews, hasLoaded } = interviewState;
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<(typeof filters)[number]["value"]>("all");
  const [editing, setEditing] = useState<Interview | null>(null);
  const [cancelId, setCancelId] = useState("");
  const [newDate, setNewDate] = useState("");
  const [newTime, setNewTime] = useState("");
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const filtered = useMemo(() => interviews.filter((interview) => {
    const matchesStatus = filter === "all" || interview.status === filter;
    const matchesQuery = `${interview.role} ${interview.type} ${interview.difficulty}`.toLowerCase().includes(query.toLowerCase());
    return matchesStatus && matchesQuery;
  }).sort((a, b) => b.scheduledAt.localeCompare(a.scheduledAt)), [interviews, filter, query]);

  const localDate = (date: Date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  };

  const openReschedule = (interview: Interview) => {
    const date = new Date(interview.scheduledAt);
    setEditing(interview);
    setError("");
    setNotice("");
    setNewDate(localDate(date));
    setNewTime(
      `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`
    );
  };

  const confirmReschedule = async () => {
    if (!editing || !newDate || !newTime || busy) return;

    setError("");
    setNotice("");

    const nextAt = new Date(`${newDate}T${newTime}:00`);

    if (
      !Number.isFinite(nextAt.getTime()) ||
      nextAt.getTime() <= Date.now()
    ) {
      setError("Choose a future date and time.");
      return;
    }

    setBusy(true);

    try {
      await interviewService.reschedule(
        editing.id,
        nextAt.toISOString()
      );

      setEditing(null);
      setNotice("Your practice session has been rescheduled.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to reschedule the interview."
      );
    } finally {
      setBusy(false);
    }
  };

  const confirmCancel = async () => {
    if (!cancelId || busy) return;

    setBusy(true);
    setError("");
    setNotice("");

    try {
      await interviewService.cancel(cancelId);

      setCancelId("");
      setNotice("The practice session was cancelled.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to cancel the interview."
      );
    } finally {
      setBusy(false);
    }
  };

  return <AppShell title="My interviews" description="Manage your upcoming and completed practice sessions">
    <PageTitle title="My interviews" description="Your practice schedule, all in one place." action={<Button asChild className="gap-2"><Link to="/schedule"><CalendarDays className="size-4" />Schedule interview</Link></Button>} />
    <InterviewDataState {...interviewState} />
    {hasLoaded && (<>
    {notice && <div role="status" className="mb-4 flex items-center justify-between border border-success/25 bg-success/5 px-4 py-2.5 text-xs text-success"><span>{notice}</span><Button variant="ghost" size="icon" className="size-7" aria-label="Dismiss notice" onClick={() => setNotice("")}><X className="size-4" /></Button></div>}
    <section className="border border-border bg-card">
      <div className="flex flex-col gap-4 border-b border-border p-4 sm:flex-row sm:items-center sm:justify-between sm:px-5">
        <div className="flex flex-wrap gap-1" role="tablist" aria-label="Filter interviews">{filters.map((item) => <Button key={item.value} role="tab" aria-selected={filter === item.value} variant={filter === item.value ? "secondary" : "ghost"} size="sm" className="h-8 px-3 text-xs" onClick={() => setFilter(item.value)}>{item.label}<span className="ml-1 text-[10px] text-muted-foreground">{item.value === "all" ? interviews.length : interviews.filter((interview) => interview.status === item.value).length}</span></Button>)}</div>
        <div className="relative w-full sm:max-w-[260px]"><Search className="absolute left-3 top-2.5 size-4 text-muted-foreground" /><Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by role or type" className="pl-9" aria-label="Search interviews" /></div>
      </div>
      {filtered.length === 0 ? <div className="px-5 py-14 text-center"><CalendarClock className="mx-auto size-7 text-muted-foreground" /><h2 className="mt-3 text-sm font-semibold">No interviews found</h2><p className="mt-1 text-xs text-muted-foreground">Try a different search or schedule a new practice session.</p><Button asChild size="sm" className="mt-4"><Link to="/schedule">Schedule interview</Link></Button></div> : <div className="divide-y divide-border">{filtered.map((interview) => <InterviewRow key={interview.id} interview={interview} onReschedule={() => openReschedule(interview)} onCancel={() => {
      setError("");
      setNotice("");
      setCancelId(interview.id);
    }} />)}</div>}
    </section>
    <p className="mt-3 text-[11px] text-muted-foreground">Your interviews and schedule changes are saved securely to your account.</p>

    <Dialog open={Boolean(editing)} onOpenChange={(open) => { if (!open && !busy) { setEditing(null); setError(""); } }}>
      <DialogContent><DialogHeader><DialogTitle>Reschedule practice</DialogTitle><DialogDescription>Choose a new time for {editing?.role ?? "your session"}.</DialogDescription></DialogHeader><div className="grid gap-4 py-2 sm:grid-cols-2"><div className="space-y-1.5"><label htmlFor="reschedule-date" className="text-sm font-medium">New date</label><Input id="reschedule-date" type="date" min={localDate(new Date())} value={newDate} onChange={(event) => setNewDate(event.target.value)} /></div><div className="space-y-1.5"><label htmlFor="reschedule-time" className="text-sm font-medium">New time</label><Input id="reschedule-time" type="time" value={newTime} onChange={(event) => setNewTime(event.target.value)} /></div></div>{error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    <DialogFooter><Button variant="outline" disabled={busy} onClick={() => { setEditing(null); setError(""); }}>Keep current time</Button><Button onClick={confirmReschedule} disabled={busy || !newDate || !newTime}>{busy ? "Saving..." : "Save new time"}</Button></DialogFooter></DialogContent>
    </Dialog>
    <Dialog open={Boolean(cancelId)} onOpenChange={(open) => { if (!open && !busy) { setCancelId(""); setError(""); } }}>
      <DialogContent><DialogHeader><DialogTitle>Cancel this practice?</DialogTitle><DialogDescription>This session will stay in your history with a cancelled status.</DialogDescription></DialogHeader>{error && <p role="alert" className="text-sm text-destructive">{error}</p>}
    <DialogFooter><Button variant="outline" disabled={busy} onClick={() => { setCancelId(""); setError(""); }}>Keep session</Button><Button variant="destructive" onClick={confirmCancel} disabled={busy}>{busy ? "Cancelling..." : "Cancel interview"}</Button></DialogFooter></DialogContent>
    </Dialog>
    </>)}
  </AppShell>;
}

function InterviewRow({ interview, onReschedule, onCancel }: { interview: Interview; onReschedule: () => void; onCancel: () => void }) {
  return <article className="flex flex-col gap-4 px-4 py-5 sm:flex-row sm:items-center sm:justify-between sm:px-5">
    <div className="flex min-w-0 items-start gap-3"><span className="grid size-10 shrink-0 place-items-center rounded-md bg-secondary text-secondary-foreground">{interview.status === "completed" ? <Check className="size-[18px]" /> : <CalendarClock className="size-[18px]" />}</span><div className="min-w-0"><div className="flex flex-wrap items-center gap-2"><h2 className="text-sm font-semibold">{interview.role}</h2><Badge variant="outline" className={statusTone(interview.status)}>{statusLabel(interview.status)}</Badge></div><p className="mt-1 text-xs text-muted-foreground">{interview.type} · {interview.difficulty} · {interview.duration} min</p><p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground"><Clock3 className="size-3.5" />{formatDateTime(interview.scheduledAt)}{interview.status === "completed" && <span className="ml-2 font-medium text-foreground">{formatSavedScore(interview.score)}</span>}</p></div></div>
    <div className="flex flex-wrap items-center gap-2 sm:justify-end">
      {interview.status === "scheduled" &&
        interview.startedAt && (
          <Button asChild size="sm" className="gap-1.5">
            <Link
              to="/interview/$interviewId"
              params={{ interviewId: interview.id }}
            >
              <CirclePlay className="size-3.5" />
              Resume interview
            </Link>
          </Button>
        )}

      {interview.status === "scheduled" &&
        !interview.startedAt && <><Button asChild size="sm" className="gap-1.5"><Link to="/prep/$interviewId" params={{ interviewId: interview.id }}><CirclePlay className="size-3.5" />Prepare</Link></Button><Button variant="outline" size="sm" onClick={onReschedule}>Reschedule</Button><Button variant="ghost" size="icon" className="size-8 text-muted-foreground" onClick={onCancel} title="Cancel interview" aria-label={`Cancel ${interview.role} interview`}><X className="size-4" /></Button></>}
      {interview.status === "completed" && <Button asChild variant="outline" size="sm" className="gap-1.5"><Link to="/reports/$interviewId" params={{ interviewId: interview.id }}><FileText className="size-3.5" />View report</Link></Button>}
      {(interview.status === "cancelled" || interview.status === "missed") && <Button asChild variant="outline" size="sm"><Link to="/schedule">Schedule again</Link></Button>}
    </div>
  </article>;
}