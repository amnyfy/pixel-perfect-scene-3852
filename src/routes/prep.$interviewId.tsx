import { useState } from "react";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, ArrowRight, AudioLines, Check, CheckCircle2, Mic, MicOff, Play, ShieldCheck, Volume2 } from "lucide-react";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useInterviews } from "@/hooks/use-interviews";
import { formatDateTime } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/prep/$interviewId")({
  head: () => ({ meta: routeMeta("Interview preparation", "Review your session setup and check your microphone before starting a simulated interview.") }),
  component: PreparationPage,
});

function PreparationPage() {
  const { interviewId } = Route.useParams();
  const navigate = useNavigate();
  const interviews = useInterviews();
  const interview = interviews.find((item) => item.id === interviewId);
  const [micStatus, setMicStatus] = useState<"untested" | "checking" | "ready" | "denied" | "unavailable">("untested");
  const [mode, setMode] = useState<"voice" | "text">("voice");
  const [consent, setConsent] = useState(false);
  const [speakerMessage, setSpeakerMessage] = useState("");
  const [notice, setNotice] = useState("");

  const checkMicrophone = async () => {
    setMicStatus("checking"); setNotice("");
    if (!navigator.mediaDevices?.getUserMedia) { setMicStatus("unavailable"); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      setMicStatus("ready");
    } catch { setMicStatus("denied"); }
  };

  const testSpeakers = () => {
    if ("speechSynthesis" in window && "SpeechSynthesisUtterance" in window) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(new SpeechSynthesisUtterance("Your speakers are ready."));
      setSpeakerMessage("A short test was played on your device.");
    } else setSpeakerMessage("Speaker playback is not available in this browser.");
  };

  const start = () => {
    if (mode === "voice" && micStatus !== "ready") { setNotice("Check your microphone first, or choose text mode to continue without it."); return; }
    if (!consent) { setNotice("Please confirm the practice privacy notice before continuing."); return; }
    void navigate({ to: "/interview/$interviewId", params: { interviewId } });
  };

  if (!interview && interviews.length === 0) return <AppShell title="Interview preparation"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">Loading your session…</div></AppShell>;
  if (!interview) return <AppShell title="Interview preparation"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center"><h1 className="text-lg font-semibold">Session not found</h1><p className="mt-2 text-sm text-muted-foreground">This practice session may have been removed.</p><Button asChild className="mt-4"><Link to="/interviews">Back to interviews</Link></Button></div></AppShell>;

  return <AppShell title="Get ready" description="A calm check-in before your practice begins">
    <PageTitle title="A moment to get ready" description="Make sure your setup feels comfortable before the conversation starts." action={<Button asChild variant="ghost" className="gap-2"><Link to="/interviews"><ArrowLeft className="size-4" />Back to interviews</Link></Button>} />
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
      <div className="space-y-6">
        <section className="border border-border bg-card">
          <div className="flex items-center justify-between border-b border-border px-5 py-4"><div><h2 className="text-sm font-semibold">Your interview</h2><p className="mt-1 text-xs text-muted-foreground">Review your configuration before you begin.</p></div><Badge variant="outline" className="border-info/20 bg-info/5 text-info">Practice session</Badge></div>
          <div className="grid gap-px bg-border sm:grid-cols-2"><SetupItem label="Job role" value={interview.role} /><SetupItem label="Interview type" value={interview.type} /><SetupItem label="Difficulty" value={interview.difficulty} /><SetupItem label="Duration" value={`${interview.duration} minutes`} /><SetupItem label="Scheduled for" value={formatDateTime(interview.scheduledAt)} /><SetupItem label="Focus topics" value={interview.topics || "General role questions"} /></div>
        </section>

        <section className="border border-border bg-card">
          <div className="border-b border-border px-5 py-4"><div className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-md bg-secondary text-secondary-foreground"><Mic className="size-4" /></span><div><h2 className="text-sm font-semibold">Audio check</h2><p className="mt-1 text-xs text-muted-foreground">Voice practice uses your browser microphone. Text is always available.</p></div></div></div>
          <div className="grid gap-5 p-5 md:grid-cols-2">
            <div className="border border-border p-4"><div className="flex items-center justify-between gap-3"><div className="flex items-center gap-2"><span className="grid size-8 place-items-center rounded-md bg-primary/10 text-primary"><Mic className="size-4" /></span><div><p className="text-xs font-semibold">Microphone</p><p className="mt-1 text-[11px] text-muted-foreground">Permission check only</p></div></div><StatusDot status={micStatus} /></div><Button type="button" variant="outline" size="sm" className="mt-4 w-full gap-2" onClick={checkMicrophone} disabled={micStatus === "checking"}>{micStatus === "checking" ? "Checking…" : micStatus === "ready" ? <><Check className="size-3.5" />Check again</> : "Check microphone"}</Button>{micStatus === "denied" && <p className="mt-2 text-[11px] leading-5 text-warning-foreground">Microphone access was denied. Allow it in your browser settings, or choose text mode.</p>}{micStatus === "unavailable" && <p className="mt-2 text-[11px] leading-5 text-muted-foreground">Microphone access is not available in this browser. You can continue in text mode.</p>}</div>
            <div className="border border-border p-4"><div className="flex items-center gap-2"><span className="grid size-8 place-items-center rounded-md bg-accent text-accent-foreground"><Volume2 className="size-4" /></span><div><p className="text-xs font-semibold">Speaker test</p><p className="mt-1 text-[11px] text-muted-foreground">Optional audio playback check</p></div></div><Button type="button" variant="outline" size="sm" className="mt-4 w-full gap-2" onClick={testSpeakers}><Play className="size-3.5" />Play test sound</Button>{speakerMessage && <p role="status" className="mt-2 text-[11px] text-muted-foreground">{speakerMessage}</p>}</div>
          </div>
        </section>

        <section className="border border-border bg-card">
          <div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">Choose your answer mode</h2><p className="mt-1 text-xs text-muted-foreground">You can take your time. This is only practice.</p></div>
          <div className="grid gap-3 p-5 sm:grid-cols-2">{([{ value: "voice", title: "Voice", detail: "Speak your answers using your microphone.", icon: Mic }, { value: "text", title: "Text", detail: "Type your answers instead of speaking.", icon: AudioLines }] as const).map(({ value, title, detail, icon: Icon }) => <button key={value} type="button" aria-pressed={mode === value} onClick={() => setMode(value)} className={`flex items-start gap-3 border p-4 text-left transition-colors ${mode === value ? "border-primary bg-primary/5" : "border-border hover:bg-muted/40"}`}><span className={`grid size-9 shrink-0 place-items-center rounded-md ${mode === value ? "bg-primary/10 text-primary" : "bg-secondary text-secondary-foreground"}`}><Icon className="size-4" /></span><span className="min-w-0"><span className="flex items-center gap-2 text-sm font-semibold">{title}{mode === value && <CheckCircle2 className="size-4 text-primary" />}</span><span className="mt-1 block text-xs leading-5 text-muted-foreground">{detail}</span></span></button>)}</div>
        </section>
        <label className="flex items-start gap-3 border border-border bg-muted/40 p-4"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} className="mt-0.5 size-4 shrink-0 accent-primary" /><span><span className="flex items-center gap-1.5 text-xs font-semibold"><ShieldCheck className="size-3.5 text-success" />Practice and privacy</span><span className="mt-1 block text-xs leading-5 text-muted-foreground">I understand this is a simulated interview. Answers and recordings stay in this browser and are not sent to an AI service.</span></span></label>
        {notice && <p role="alert" className="border border-warning/30 bg-warning/10 px-4 py-3 text-xs text-warning-foreground">{notice}</p>}
        <div className="flex flex-wrap justify-end gap-2"><Button asChild variant="outline"><Link to="/interviews">Not now</Link></Button><Button onClick={start} className="gap-2">Start practice<ArrowRight className="size-4" /></Button></div>
      </div>
      <aside className="border border-border bg-card p-5 xl:sticky xl:top-[88px]"><h2 className="text-sm font-semibold">A few reminders</h2><ul className="mt-4 space-y-3">{["Take a breath between questions.", "There are no perfect answers here.", "You can finish the practice at any time.", "Your report uses demonstration scores."].map((item) => <li key={item} className="flex items-start gap-2.5 text-xs leading-5 text-muted-foreground"><span className="mt-1 grid size-4 shrink-0 place-items-center rounded-full bg-success/10 text-success"><Check className="size-2.5" /></span>{item}</li>)}</ul><div className="mt-5 border-t border-border pt-4"><p className="text-[11px] font-medium text-muted-foreground">Audio fallback</p><p className="mt-1.5 text-xs leading-5 text-muted-foreground">If you can't use a microphone, select text mode. Your practice will continue without audio.</p>{micStatus === "denied" && <span className="mt-3 inline-flex items-center gap-1.5 text-[11px] text-warning-foreground"><MicOff className="size-3.5" />Text mode is ready to use</span>}</div></aside>
    </div>
  </AppShell>;
}

function SetupItem({ label, value }: { label: string; value: string }) {
  return <div className="bg-card px-5 py-4"><p className="text-[11px] text-muted-foreground">{label}</p><p className="mt-1.5 text-xs font-semibold">{value}</p></div>;
}

function StatusDot({ status }: { status: "untested" | "checking" | "ready" | "denied" | "unavailable" }) {
  const tones = { untested: "bg-muted-foreground", checking: "bg-warning", ready: "bg-success", denied: "bg-destructive", unavailable: "bg-muted-foreground" };
  const labels = { untested: "Not checked", checking: "Checking", ready: "Ready", denied: "Denied", unavailable: "Unavailable" };
  return <span className="flex items-center gap-1.5 text-[10px] text-muted-foreground"><span className={`size-2 rounded-full ${tones[status]}`} />{labels[status]}</span>;
}