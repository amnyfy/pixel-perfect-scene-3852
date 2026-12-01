import { useState } from "react";
import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { ArrowLeft, ArrowRight, CalendarDays, CheckCircle2, Clock3, FileText, Info, Sparkles, Trash2 } from "lucide-react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { AppShell, PageTitle } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { interviewService } from "@/services/interview-service";
import { routeMeta } from "@/lib/route-meta";
import type { Difficulty, InterviewType } from "@/types/interview-ai";

export const Route = createFileRoute("/schedule")({
  head: () => ({ meta: routeMeta("Schedule an interview", "Configure a personalized InterviewAI practice session for your next career step.") }),
  component: SchedulePage,
});

const roles = ["Software Developer", "Frontend Developer", "Backend Developer", "Full Stack Developer", "Python Developer", "Java Developer", "Data Analyst", "AI/ML Engineer"];
const types: InterviewType[] = ["Technical", "HR", "Behavioral", "Mixed"];
const difficulties: Difficulty[] = ["Beginner", "Intermediate", "Advanced"];
const durations = [10, 15, 20, 30];
const times = [{ value: "09:30", label: "9:30 AM" }, { value: "11:00", label: "11:00 AM" }, { value: "13:30", label: "1:30 PM" }, { value: "15:00", label: "3:00 PM" }, { value: "16:30", label: "4:30 PM" }];

const schema = z.object({
  role: z.string().min(1, "Choose a job role."),
  type: z.enum(["Technical", "HR", "Behavioral", "Mixed"]),
  difficulty: z.enum(["Beginner", "Intermediate", "Advanced"]),
  duration: z.coerce.number().refine((value) => durations.includes(value), "Choose a session duration."),
  date: z.string().min(1, "Choose a preferred date.").refine((value) => value >= new Date().toISOString().slice(0, 10), "Choose today or a future date."),
  time: z.string().min(1, "Choose a time slot."),
  topics: z.string().max(400, "Keep notes under 400 characters."),
});
type ScheduleValues = z.infer<typeof schema>;

function SchedulePage() {
  const navigate = useNavigate();
  const [resumeName, setResumeName] = useState("");
  const [scheduledId, setScheduledId] = useState("");
  const [submitError, setSubmitError] = useState("");
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<z.input<typeof schema>, any, ScheduleValues>({ resolver: zodResolver(schema), defaultValues: { role: "Frontend Developer", type: "Technical", difficulty: "Intermediate", duration: 20, date: "", time: "", topics: "" } });
  const selected = watch();

  const onSubmit = async (values: ScheduleValues) => {
    setSubmitError("");
    try {
    const scheduledAt = new Date(`${values.date}T${values.time}:00`).toISOString();
    const created = await interviewService.create({ role: values.role, type: values.type, difficulty: values.difficulty, duration: values.duration, scheduledAt, topics: values.topics.trim(), ...(resumeName ? { resumeName } : {}) });
    setScheduledId(created.id);
    } catch (error) {
      setSubmitError(
        error instanceof Error
          ? error.message
          : "Unable to schedule interview."
      );
    }
  };

  const dateLabel = selected.date ? new Intl.DateTimeFormat("en", { weekday: "long", month: "long", day: "numeric" }).format(new Date(`${selected.date}T12:00:00`)) : "Choose a date";
  const timeLabel = times.find((slot) => slot.value === selected.time)?.label ?? "Choose a time";

  if (scheduledId) return <AppShell title="Schedule interview"><section className="mx-auto max-w-xl rounded-xl border border-border bg-card p-7 text-center sm:p-10"><span className="mx-auto grid size-14 place-items-center rounded-full bg-success/10 text-success"><CheckCircle2 className="size-7" /></span><p className="mt-5 text-xs font-semibold uppercase tracking-[0.12em] text-success">Session confirmed</p><h1 className="mt-2 text-2xl font-semibold">Your practice is on the calendar.</h1><p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted-foreground">Your interview has been saved to your account. Find it in your upcoming sessions whenever you're ready.</p><div className="mt-6 flex flex-col justify-center gap-2 sm:flex-row"><Button asChild><Link to="/dashboard">Go to dashboard</Link></Button><Button variant="outline" onClick={() => navigate({ to: "/prep/$interviewId", params: { interviewId: scheduledId } })}>Prepare now<ArrowRight className="ml-2 size-4" /></Button></div></section></AppShell>;

  return <AppShell title="Schedule interview" description="Set up a practice session that fits your goals">
    <PageTitle title="Schedule an interview" description="Choose your focus and set aside a little time to practice." action={<Button asChild variant="ghost" className="gap-2"><Link to="/dashboard"><ArrowLeft className="size-4" />Back to overview</Link></Button>} />
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      {submitError && (
        <div role="alert" className="mb-4 border border-destructive/30 p-3 text-sm text-destructive">
          {submitError}
        </div>
      )}
      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div className="space-y-6">
          <section className="rounded-xl border border-border bg-card">
            <div className="border-b border-border px-5 py-4"><div className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-md bg-primary/10 text-primary"><Sparkles className="size-4" /></span><div><h2 className="text-sm font-semibold">Interview setup</h2><p className="mt-1 text-xs text-muted-foreground">Tailor the conversation to the opportunity you're preparing for.</p></div></div></div>
            <div className="grid gap-5 p-5 sm:grid-cols-2">
              <Field label="Job role" error={errors.role?.message}><select id="role" className="h-10 w-full border border-input bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring" {...register("role")}>{roles.map((role) => <option key={role} value={role}>{role}</option>)}</select></Field>
              <Field label="Interview type" error={errors.type?.message}><select id="type" className="h-10 w-full border border-input bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring" {...register("type")}>{types.map((type) => <option key={type}>{type}</option>)}</select></Field>
              <Field label="Difficulty" error={errors.difficulty?.message}><select id="difficulty" className="h-10 w-full border border-input bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring" {...register("difficulty")}>{difficulties.map((difficulty) => <option key={difficulty}>{difficulty}</option>)}</select></Field>
              <Field label="Duration" error={errors.duration?.message}><select id="duration" className="h-10 w-full border border-input bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring" {...register("duration")}>{durations.map((duration) => <option key={duration} value={duration}>{duration} minutes</option>)}</select></Field>
            </div>
          </section>

          <section className="rounded-xl border border-border bg-card">
            <div className="border-b border-border px-5 py-4"><div className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-md bg-accent text-accent-foreground"><CalendarDays className="size-4" /></span><div><h2 className="text-sm font-semibold">Date and time</h2><p className="mt-1 text-xs text-muted-foreground">Pick a time when you can focus without rushing.</p></div></div></div>
            <div className="grid gap-5 p-5 sm:grid-cols-2"><Field label="Preferred date" error={errors.date?.message}><Input id="date" type="date" min={new Date().toISOString().slice(0, 10)} {...register("date")} /></Field><Field label="Available time slot" error={errors.time?.message}><select id="time" className="h-10 w-full border border-input bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring" {...register("time")}><option value="">Select a time</option>{times.map((slot) => <option key={slot.value} value={slot.value}>{slot.label}</option>)}</select></Field></div>
          </section>

          <section className="rounded-xl border border-border bg-card">
            <div className="border-b border-border px-5 py-4"><h2 className="text-sm font-semibold">A little more context <span className="font-normal text-muted-foreground">(optional)</span></h2><p className="mt-1 text-xs text-muted-foreground">Share a resume or topics you'd like to focus on.</p></div>
            <div className="space-y-5 p-5"><div className="space-y-1.5"><Label htmlFor="topics">Topics or instructions</Label><Textarea id="topics" rows={3} maxLength={400} placeholder="For example: accessibility, state management, communicating trade-offs…" {...register("topics")} />{errors.topics && <p className="text-xs text-destructive">{errors.topics.message}</p>}</div><div className="space-y-2"><Label htmlFor="resume">Resume PDF</Label>{resumeName ? <div className="flex items-center justify-between border border-border bg-muted/40 px-3 py-2.5"><span className="flex min-w-0 items-center gap-2 truncate text-xs"><FileText className="size-4 shrink-0 text-primary" />{resumeName}</span><Button type="button" variant="ghost" size="icon" className="size-8 shrink-0 text-muted-foreground" onClick={() => setResumeName("")} aria-label="Remove resume"><Trash2 className="size-4" /></Button></div> : <Input id="resume" type="file" accept="application/pdf,.pdf" className="h-auto py-2 text-xs file:mr-3 file:rounded-sm file:border-0 file:bg-secondary file:px-3 file:py-1.5 file:text-xs file:font-medium" onChange={(event) => { const file = event.target.files?.[0]; if (file && file.type === "application/pdf") setResumeName(file.name); }} />}<p className="text-[11px] text-muted-foreground">Optional · PDF files only · Used as a local demo attachment</p></div></div>
          </section>
          <div className="flex flex-wrap justify-end gap-2"><Button asChild variant="outline"><Link to="/dashboard">Cancel</Link></Button><Button type="submit" disabled={isSubmitting} className="gap-2">{isSubmitting ? "Scheduling..." : "Confirm interview"}<ArrowRight className="size-4" /></Button></div>
        </div>

        <aside className="rounded-xl border border-border bg-card xl:sticky xl:top-[88px]">
          <div className="border-b border-border px-5 py-4"><div className="flex items-center gap-2"><span className="grid size-8 place-items-center rounded-md bg-secondary text-secondary-foreground"><Info className="size-4" /></span><div><h2 className="text-sm font-semibold">Session summary</h2><p className="mt-1 text-xs text-muted-foreground">Review your configuration</p></div></div></div>
          <div className="space-y-4 p-5"><SummaryLine label="Role" value={selected.role || "Not selected"} /><SummaryLine label="Type" value={selected.type || "Not selected"} /><SummaryLine label="Difficulty" value={selected.difficulty || "Not selected"} /><SummaryLine label="Duration" value={`${selected.duration || 20} minutes`} /><div className="border-t border-border pt-4"><p className="text-[11px] font-medium text-muted-foreground">Preferred time</p><div className="mt-2 flex items-start gap-2"><CalendarDays className="mt-0.5 size-4 text-primary" /><div><p className="text-xs font-medium">{dateLabel}</p><p className="mt-1 flex items-center gap-1.5 text-xs text-muted-foreground"><Clock3 className="size-3.5" />{timeLabel}</p></div></div></div>{resumeName && <div className="flex items-center gap-2 border-t border-border pt-4 text-xs"><FileText className="size-4 text-primary" />Resume attached</div>}<div className="border border-info/25 bg-info/5 p-3 text-xs leading-5 text-muted-foreground"><Info className="mb-1 inline size-3.5 text-info" /> Your practice session is saved to your account. No calendar invitation will be sent. You can personalize the interview using a job description after scheduling.</div></div>
        </aside>
      </div>
    </form>
  </AppShell>;
}

function Field({ label, error, children }: { label: string; error?: string | undefined; children: React.ReactNode }) {
  const id = label.toLowerCase().replace(/[^a-z]+/g, "-");
  return <div className="space-y-1.5"><Label htmlFor={id}>{label}</Label>{children}{error && <p role="alert" className="text-xs text-destructive">{error}</p>}</div>;
}

function SummaryLine({ label, value }: { label: string; value: string }) {
  return <div className="flex items-center justify-between gap-4"><span className="text-xs text-muted-foreground">{label}</span><span className="text-right text-xs font-medium">{value}</span></div>;
}