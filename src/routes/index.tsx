import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowRight, AudioLines, BarChart3, CalendarCheck2, Check, CirclePlay, Clock3, MessageSquareText, ShieldCheck, Sparkles, Target } from "lucide-react";
import { Button } from "@/components/ui/button";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/")({
  head: () => ({ meta: routeMeta("Your next interview starts here", "Practice personalized interviews in a calm, focused workspace. Build confidence with realistic questions and clear feedback.") }),
  component: LandingPage,
});

const features = [
  { icon: Sparkles, title: "Personalized questions", text: "Choose a role, difficulty, and focus areas for a session shaped around your goals." },
  { icon: AudioLines, title: "Voice or text practice", text: "Get comfortable speaking your answers, or use text when that works better for you." },
  { icon: CalendarCheck2, title: "Practice on your time", text: "Schedule a session that fits your routine and keep your preparation organized." },
  { icon: BarChart3, title: "Useful performance notes", text: "Review skill breakdowns, strengths, and next steps after each practice session." },
];

function LandingPage() {
  return <div className="min-h-screen bg-background text-foreground">
    <header className="mx-auto flex h-[76px] max-w-[1240px] items-center justify-between px-5 sm:px-8">
      <Link to="/" className="flex items-center gap-2.5" aria-label="InterviewAI home"><span className="grid size-9 place-items-center rounded-lg bg-primary text-primary-foreground"><Sparkles className="size-[18px]" /></span><span className="text-[16px] font-semibold">Interview<span className="text-primary">AI</span></span></Link>
      <nav className="hidden items-center gap-8 text-sm text-muted-foreground md:flex" aria-label="Main navigation">
        <a href="#features" className="transition-colors hover:text-foreground">Features</a><a href="#how-it-works" className="transition-colors hover:text-foreground">How it works</a>
      </nav>
      <div className="flex items-center gap-2 sm:gap-3"><Button asChild variant="ghost" size="sm"><Link to="/login">Log in</Link></Button><Button asChild size="sm" className="gap-2"><Link to="/register">Get started<ArrowRight className="size-4" /></Link></Button></div>
    </header>

    <main>
      <section className="relative overflow-hidden border-y border-border bg-card">
        <div className="mx-auto grid max-w-[1240px] items-center gap-14 px-5 py-14 sm:px-8 sm:py-20 lg:grid-cols-[0.92fr_1.08fr] lg:gap-10 lg:py-[88px]">
          <div className="relative z-10 max-w-[540px]">
            <div className="mb-6 inline-flex items-center gap-2 border border-border bg-background px-3 py-1.5 text-xs font-medium text-muted-foreground"><span className="size-1.5 rounded-full bg-success" /> A better way to practice</div>
            <h1 className="text-[42px] font-semibold leading-[1.1] tracking-normal sm:text-[52px]">Your Next Interview Starts Here.</h1>
            <p className="mt-5 max-w-[480px] text-base leading-7 text-muted-foreground">Prepare for the conversations ahead with personalized practice interviews, thoughtful questions, and feedback you can put to work.</p>
            <div className="mt-8 flex flex-wrap gap-3"><Button asChild size="lg" className="gap-2"><Link to="/register">Start your interview<ArrowRight className="size-4" /></Link></Button><Button asChild size="lg" variant="outline" className="gap-2"><a href="#features"><CirclePlay className="size-4" />Explore features</a></Button></div>
            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-muted-foreground"><span className="inline-flex items-center gap-1.5"><Check className="size-3.5 text-success" />Personal practice account</span><span className="inline-flex items-center gap-1.5"><ShieldCheck className="size-3.5 text-success" />Private practice space</span></div>
          </div>
          <div className="relative mx-auto w-full max-w-[620px] lg:ml-auto">
            <div className="relative border border-border bg-background p-3 shadow-[0_20px_60px_-32px_var(--foreground)] sm:p-5">
              <div className="flex items-center justify-between border-b border-border pb-4"><div className="flex items-center gap-3"><div className="grid size-10 place-items-center rounded-md bg-primary/10 text-primary"><Target className="size-5" /></div><div><p className="text-sm font-semibold">Practice overview</p><p className="text-xs text-muted-foreground">Your preparation, at a glance</p></div></div><span className="rounded-full bg-success/10 px-2.5 py-1 text-[11px] font-medium text-success">On track</span></div>
              <div className="grid grid-cols-3 gap-3 py-5"><div className="border border-border bg-card p-3"><p className="text-[11px] text-muted-foreground">Completed</p><p className="mt-1 text-xl font-semibold">08 <span className="text-xs font-normal text-muted-foreground">sessions</span></p></div><div className="border border-border bg-card p-3"><p className="text-[11px] text-muted-foreground">Average score</p><p className="mt-1 text-xl font-semibold">82<span className="text-xs font-normal text-muted-foreground">/100</span></p></div><div className="border border-border bg-card p-3"><p className="text-[11px] text-muted-foreground">Next session</p><p className="mt-1 text-sm font-semibold">Tomorrow</p></div></div>
              <div className="grid gap-4 sm:grid-cols-[1.35fr_0.9fr]">
                <div className="border border-border bg-card p-4"><div className="flex items-center justify-between"><div><p className="text-xs font-semibold">Skill progress</p><p className="mt-1 text-[10px] text-muted-foreground">Across your recent practice</p></div><BarChart3 className="size-4 text-muted-foreground" /></div><div className="mt-5 flex h-[98px] items-end gap-2 border-b border-border px-1">{[32, 48, 41, 61, 53, 77, 68, 88, 79, 94, 82, 100].map((height, index) => <span key={index} className={`flex-1 rounded-t-[2px] ${index > 8 ? "bg-primary" : "bg-primary/25"}`} style={{ height: `${height}%` }} />)}</div><div className="mt-2 flex justify-between text-[10px] text-muted-foreground"><span>Communication</span><span>Problem solving</span></div></div>
                <div className="flex flex-col justify-between border border-border bg-card p-4"><div><div className="flex items-center justify-between"><p className="text-xs font-semibold">Next practice</p><Clock3 className="size-4 text-muted-foreground" /></div><div className="mt-4 border-l-2 border-primary pl-3"><p className="text-sm font-semibold">Frontend Developer</p><p className="mt-1 text-xs text-muted-foreground">Technical · Intermediate</p><p className="mt-2 text-[11px] font-medium text-primary">Tomorrow, 2:00 PM</p></div></div><div className="mt-6 flex items-center gap-2 text-[11px] text-muted-foreground"><MessageSquareText className="size-3.5" /> 5 thoughtful questions</div></div>
              </div>
              <div className="mt-4 flex items-center justify-between border border-border bg-card px-4 py-3"><div className="flex items-center gap-3"><span className="grid size-8 place-items-center rounded-full bg-accent text-accent-foreground"><AudioLines className="size-4" /></span><div><p className="text-xs font-semibold">Voice practice, when you're ready</p><p className="mt-0.5 text-[10px] text-muted-foreground">Switch to text anytime</p></div></div><span className="size-2 rounded-full bg-success" /></div>
            </div>
            <div className="absolute -bottom-6 -left-6 -z-10 h-40 w-40 border border-primary/10 bg-primary/5" aria-hidden="true" />
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-[1240px] scroll-mt-8 px-5 py-16 sm:px-8 sm:py-20">
        <div className="max-w-[560px]"><p className="text-xs font-semibold uppercase tracking-[0.12em] text-primary">Built for your next step</p><h2 className="mt-3 text-3xl font-semibold leading-tight">Practice that moves you forward.</h2><p className="mt-3 text-sm leading-6 text-muted-foreground">Turn preparation into a steady habit with a space designed around how interviews really feel.</p></div>
        <div className="mt-9 grid gap-px border border-border bg-border sm:grid-cols-2 lg:grid-cols-4">{features.map(({ icon: Icon, title, text }) => <article key={title} className="bg-background p-5 sm:p-6"><div className="grid size-10 place-items-center rounded-md bg-secondary text-secondary-foreground"><Icon className="size-5" /></div><h3 className="mt-4 text-sm font-semibold">{title}</h3><p className="mt-2 text-sm leading-6 text-muted-foreground">{text}</p></article>)}</div>
      </section>

      <section id="how-it-works" className="scroll-mt-8 border-y border-border bg-muted/50"><div className="mx-auto max-w-[1240px] px-5 py-16 sm:px-8 sm:py-20"><div className="text-center"><p className="text-xs font-semibold uppercase tracking-[0.12em] text-primary">A clear path to confidence</p><h2 className="mt-3 text-3xl font-semibold">Three steps. One stronger interview.</h2></div><div className="mt-10 grid gap-8 md:grid-cols-3">{[{ n: "01", title: "Choose your focus", text: "Set a role, interview type, difficulty, and the topics you want to explore." }, { n: "02", title: "Practice the conversation", text: "Answer thoughtful questions in voice or text, at a pace that feels right." }, { n: "03", title: "Learn from the report", text: "Review clear feedback and take a practical next step in your preparation." }].map((step) => <div key={step.n} className="border-t border-border pt-4"><p className="text-xs font-semibold text-primary">{step.n}</p><h3 className="mt-3 text-lg font-semibold">{step.title}</h3><p className="mt-2 max-w-sm text-sm leading-6 text-muted-foreground">{step.text}</p></div>)}</div></div></section>
    </main>
    <footer className="mx-auto flex max-w-[1240px] flex-col gap-4 px-5 py-7 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-8"><Link to="/" className="flex items-center gap-2 font-semibold text-foreground"><span className="grid size-7 place-items-center rounded-md bg-primary text-primary-foreground"><Sparkles className="size-3.5" /></span>InterviewAI</Link><p>Practice is personal. Your progress belongs to you.</p><p>© 2026 InterviewAI · AI Interview Platform</p></footer>
  </div>;
}