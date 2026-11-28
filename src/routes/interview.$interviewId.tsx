import { useEffect, useRef, useState } from "react";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { AudioLines, Check, Clock3, Mic, MicOff, MoreHorizontal, RotateCcw, Send, ShieldCheck, Sparkles, Volume2, VolumeX } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { useInterviews } from "@/hooks/use-interviews";
import { formatDateTime } from "@/lib/format";
import { routeMeta } from "@/lib/route-meta";
import { interviewService, sessionService } from "@/services/mock-store";
import type { InterviewMessage } from "@/types/interview-ai";

export const Route = createFileRoute("/interview/$interviewId")({
  head: () => ({ meta: routeMeta("Live practice interview", "Take a focused simulated interview with demo questions and voice or text answer options.") }),
  component: LiveInterviewPage,
});

const questions = [
  "Tell me about a project you worked on recently. What was your role, and what did you learn?",
  "How do you approach a technical problem when there are several possible solutions?",
  "Describe a time you received feedback that changed how you worked. What did you do next?",
  "What would you like to learn or contribute in your next role?",
  "Is there anything else about your experience you'd like to highlight?",
];
const getQuestion = (index: number) => questions[index % questions.length] ?? "Tell me about a project you worked on recently. What did you learn?";

function LiveInterviewPage() {
  const { interviewId } = Route.useParams();
  const navigate = useNavigate();
  const interviews = useInterviews();
  const interview = interviews.find((item) => item.id === interviewId);
  const [messages, setMessages] = useState<InterviewMessage[]>([]);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [answer, setAnswer] = useState("");
  const [status, setStatus] = useState<"waiting" | "recording" | "processing" | "error">("waiting");
  const [remainingSeconds, setRemainingSeconds] = useState(20 * 60);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [recordedBytes, setRecordedBytes] = useState(0);
  const [isMuted, setIsMuted] = useState(false);
  const [showEndDialog, setShowEndDialog] = useState(false);
  const [notice, setNotice] = useState("");
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startedAtRef = useRef(0);

  useEffect(() => {
    if (!interview) return;
    setRemainingSeconds(interview.duration * 60);
  }, [interview]);

  useEffect(() => {
    const saved = sessionService.get(interviewId).messages;
    setMessages(saved);
    setQuestionIndex(saved.filter((message) => message.speaker === "candidate").length);
  }, [interviewId]);

  useEffect(() => {
    if (!interview || showEndDialog) return;
    const interval = window.setInterval(() => {
      setRemainingSeconds((value) => {
        if (value <= 1) { window.clearInterval(interval); setShowEndDialog(true); return 0; }
        return value - 1;
      });
    }, 1000);
    return () => window.clearInterval(interval);
  }, [interview, showEndDialog]);

  useEffect(() => {
    if (status !== "recording") return;
    const interval = window.setInterval(() => setRecordingSeconds(Math.floor((Date.now() - startedAtRef.current) / 1000)), 250);
    return () => window.clearInterval(interval);
  }, [status]);

  useEffect(() => () => {
    recorderRef.current?.stop();
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  const endAndReport = (completedQuestions = messages.filter((message) => message.speaker === "candidate").length) => {
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
    streamRef.current?.getTracks().forEach((track) => track.stop());
    if (interview) interviewService.update(interview.id, { status: "completed", questionsAnswered: completedQuestions, score: 82 });
    setShowEndDialog(false);
    void navigate({ to: "/reports/$interviewId", params: { interviewId } });
  };

  const toggleRecording = async () => {
    if (status === "recording") {
      recorderRef.current?.stop();
      streamRef.current?.getTracks().forEach((track) => track.stop());
      setStatus("waiting");
      return;
    }
    setNotice("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setStatus("error"); setNotice("Audio recording isn't supported here. Type your answer below to continue."); return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => { if (event.data.size > 0) chunksRef.current.push(event.data); };
      recorder.onstop = () => {
        const recording = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        setRecordedBytes(recording.size);
        setRecordingSeconds(Math.floor((Date.now() - startedAtRef.current) / 1000));
        stream.getTracks().forEach((track) => track.stop());
      };
      recorderRef.current = recorder;
      startedAtRef.current = Date.now();
      setRecordingSeconds(0);
      recorder.start();
      setStatus("recording");
    } catch {
      setStatus("error"); setNotice("Microphone permission wasn't available. You can continue using text instead.");
    }
  };

  const submitAnswer = async () => {
    const text = answer.trim();
    if (!text) { setNotice("Type an answer before continuing. Audio isn't transcribed in this demo."); return; }
    if (status === "recording") { recorderRef.current?.stop(); streamRef.current?.getTracks().forEach((track) => track.stop()); setStatus("waiting"); }
    setNotice(""); setStatus("processing");
    const questionText = getQuestion(questionIndex);
    const timestamp = new Date().toISOString();
    const nextMessages: InterviewMessage[] = [...messages,
      { id: `${interviewId}-question-${questionIndex + 1}`, speaker: "interviewer", text: questionText, createdAt: timestamp },
      { id: `${interviewId}-answer-${questionIndex + 1}`, speaker: "candidate", text, createdAt: timestamp },
    ];
    setMessages(nextMessages); sessionService.save(interviewId, nextMessages); setAnswer("");
    const answered = questionIndex + 1;
    if (answered >= questions.length) {
      await new Promise((resolve) => window.setTimeout(resolve, 600));
      endAndReport(answered);
      return;
    }
    await new Promise((resolve) => window.setTimeout(resolve, 650));
    setQuestionIndex(answered); setStatus("waiting");
  };

  const repeatQuestion = () => {
    setNotice("Question repeated in the practice view.");
    if (!isMuted && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window) {
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(new SpeechSynthesisUtterance(getQuestion(questionIndex)));
    }
  };

  if (!interview && interviews.length === 0) return <AppShell title="Interview"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center text-sm text-muted-foreground">Preparing your practice session…</div></AppShell>;
  if (!interview) return <AppShell title="Interview"><div className="mx-auto max-w-xl border border-border bg-card p-8 text-center"><h1 className="text-lg font-semibold">Session not found</h1><Button asChild className="mt-4"><Link to="/interviews">Back to interviews</Link></Button></div></AppShell>;

  const currentQuestion = getQuestion(questionIndex);
  const minutes = Math.floor(remainingSeconds / 60).toString().padStart(2, "0");
  const seconds = (remainingSeconds % 60).toString().padStart(2, "0");

  return <AppShell title="Practice interview" description="Simulated interview · Your answers stay in this browser">
    <div className="mx-auto max-w-[1080px]">
      <header className="mb-5 flex flex-wrap items-center justify-between gap-3 border border-border bg-card px-4 py-3 sm:px-5"><div className="flex min-w-0 items-center gap-3"><span className="grid size-9 shrink-0 place-items-center rounded-md bg-primary/10 text-primary"><Sparkles className="size-4" /></span><div className="min-w-0"><p className="truncate text-sm font-semibold">{interview.role}</p><p className="mt-1 text-[11px] text-muted-foreground">{interview.difficulty} · {interview.type} · Question {Math.min(questionIndex + 1, questions.length)} of {questions.length}</p></div></div><div className="flex items-center gap-2 sm:gap-4"><Badge variant="outline" className="gap-1.5 border-success/20 bg-success/5 text-success"><span className="size-1.5 rounded-full bg-success" />Demo mode</Badge><span className="flex items-center gap-1.5 font-mono text-xs font-semibold tabular-nums"><Clock3 className="size-3.5 text-muted-foreground" />{minutes}:{seconds}</span><Button variant="outline" size="sm" className="h-8" onClick={() => setShowEndDialog(true)}>End interview</Button></div></header>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.1fr)_minmax(300px,0.9fr)]">
        <section className="flex min-h-[550px] flex-col border border-border bg-card">
          <div className="flex items-start justify-between border-b border-border px-5 py-4"><div><p className="text-[10px] font-semibold uppercase tracking-[0.12em] text-primary">Current question</p><p className="mt-1 text-xs text-muted-foreground">A demonstration prompt · Not generated by an AI model</p></div><Button variant="ghost" size="icon" className="size-8 text-muted-foreground" title="More options" aria-label="More options"><MoreHorizontal className="size-4" /></Button></div>
          <div className="flex flex-1 flex-col items-center justify-center px-5 py-9 text-center sm:px-10"><div className={`grid size-[76px] place-items-center rounded-full ${status === "processing" ? "bg-accent text-accent-foreground" : "bg-primary/10 text-primary"}`}><Sparkles className={`size-8 ${status === "processing" ? "animate-pulse" : ""}`} /></div><p className="mt-4 text-xs font-medium text-muted-foreground">{status === "processing" ? "Preparing the next question…" : status === "recording" ? "Listening to your response…" : "Interviewer"}</p><h1 className="mt-5 max-w-[600px] text-xl font-medium leading-8 sm:text-[24px] sm:leading-9">{currentQuestion}</h1><div className="mt-6 flex items-center gap-2"><Button variant="outline" size="sm" className="gap-1.5" onClick={repeatQuestion}><RotateCcw className="size-3.5" />Repeat question</Button><Button variant="ghost" size="sm" className="gap-1.5 text-muted-foreground" onClick={() => setIsMuted((value) => !value)} aria-label={isMuted ? "Unmute interviewer voice" : "Mute interviewer voice"}>{isMuted ? <VolumeX className="size-3.5" /> : <Volume2 className="size-3.5" />}{isMuted ? "Muted" : "Voice on"}</Button></div></div>
          <div className="border-t border-border bg-muted/30 p-4 sm:p-5"><div className="mb-2 flex items-center justify-between"><label htmlFor="answer" className="text-xs font-semibold">Your answer</label><span className="text-[10px] text-muted-foreground">Text fallback · Audio is not transcribed</span></div><Textarea id="answer" value={answer} onChange={(event) => setAnswer(event.target.value)} placeholder="Take a moment, then share your answer…" rows={4} disabled={status === "processing"} /><div className="mt-3 flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-2"><Button type="button" variant={status === "recording" ? "destructive" : "outline"} size="sm" className="gap-1.5" onClick={toggleRecording} disabled={status === "processing"}>{status === "recording" ? <MicOff className="size-3.5" /> : <Mic className="size-3.5" />}{status === "recording" ? `Stop · ${Math.floor(recordingSeconds / 60).toString().padStart(2, "0")}:${(recordingSeconds % 60).toString().padStart(2, "0")}` : "Start recording"}</Button>{status === "recording" && <div className="audio-wave flex h-7 items-center gap-1" aria-label="Microphone activity"><span /><span /><span /><span /><span /><span /><span /><span /><span /></div>}{recordedBytes > 0 && status !== "recording" && <span className="text-[10px] text-muted-foreground">Local recording captured ({Math.max(1, Math.round(recordedBytes / 1024))} KB) · {recordingSeconds}s</span>}</div><Button size="sm" className="gap-1.5" onClick={submitAnswer} disabled={status === "processing"}><Send className="size-3.5" />Submit answer</Button></div>{notice && <p role="status" className="mt-3 text-xs text-warning-foreground">{notice}</p>}</div>
        </section>

        <aside className="flex min-h-[550px] flex-col border border-border bg-card"><div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">Conversation</h2><p className="mt-1 text-xs text-muted-foreground">Your practice transcript appears here.</p></div><div className="flex-1 space-y-4 overflow-y-auto p-4">{messages.length === 0 ? <div className="grid min-h-[320px] place-items-center text-center"><div><div className="mx-auto grid size-11 place-items-center rounded-full bg-secondary text-secondary-foreground"><AudioLines className="size-5" /></div><p className="mt-3 text-xs font-medium">Your conversation starts here</p><p className="mt-1 max-w-[220px] text-[11px] leading-5 text-muted-foreground">Questions and text answers will appear here as you practice.</p></div></div> : messages.map((message) => <div key={message.id} className={`max-w-[92%] border p-3 ${message.speaker === "candidate" ? "ml-auto border-primary/20 bg-primary/5" : "border-border bg-muted/40"}`}><div className="mb-1.5 flex items-center justify-between gap-3"><span className="text-[10px] font-semibold">{message.speaker === "candidate" ? "You" : "Interviewer"}</span><span className="text-[9px] text-muted-foreground">{new Date(message.createdAt).toLocaleTimeString("en", { hour: "numeric", minute: "2-digit" })}</span></div><p className="text-xs leading-5 text-muted-foreground">{message.text}</p></div>)}</div><div className="border-t border-border px-4 py-3"><p className="flex items-center gap-1.5 text-[10px] text-muted-foreground"><ShieldCheck className="size-3.5 text-success" />Local demonstration session · No AI service connected</p></div></aside>
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-[11px] text-muted-foreground"><span>Scheduled {formatDateTime(interview.scheduledAt)}</span><Link to="/interviews" className="text-primary hover:underline">Leave session</Link></div>
    </div>

    <Dialog open={showEndDialog} onOpenChange={setShowEndDialog}><DialogContent><DialogHeader><DialogTitle>Finish this practice?</DialogTitle><DialogDescription>Your progress so far will be kept and a demonstration report will be available.</DialogDescription></DialogHeader><DialogFooter><Button variant="outline" onClick={() => setShowEndDialog(false)}>Continue practicing</Button><Button onClick={() => endAndReport()}>Finish and view report</Button></DialogFooter></DialogContent></Dialog>
  </AppShell>;
}