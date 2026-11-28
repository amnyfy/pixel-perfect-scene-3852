import { Link } from "@tanstack/react-router";
import { ArrowLeft, AudioLines, Check, ShieldCheck, Sparkles } from "lucide-react";
import type { ReactNode } from "react";

export function AuthLayout({ children, eyebrow, title, description }: { children: ReactNode; eyebrow: string; title: string; description: string }) {
  return <main className="grid min-h-screen bg-background lg:grid-cols-[minmax(0,1fr)_minmax(340px,0.82fr)]">
    <section className="flex min-h-screen flex-col px-5 py-6 sm:px-10 lg:px-14">
      <Link to="/" className="flex w-fit items-center gap-2.5 text-sm font-semibold" aria-label="InterviewAI home"><span className="grid size-9 place-items-center rounded-lg bg-primary text-primary-foreground"><Sparkles className="size-[18px]" /></span>Interview<span className="-ml-2 text-primary">AI</span></Link>
      <div className="mx-auto flex w-full max-w-[430px] flex-1 flex-col justify-center py-12">
        <Link to="/" className="mb-7 inline-flex w-fit items-center gap-1.5 text-xs text-muted-foreground transition-colors hover:text-foreground"><ArrowLeft className="size-3.5" />Back to home</Link>
        <p className="text-xs font-semibold uppercase tracking-[0.12em] text-primary">{eyebrow}</p>
        <h1 className="mt-3 text-3xl font-semibold">{title}</h1>
        <p className="mt-2 text-sm leading-6 text-muted-foreground">{description}</p>
        <div className="mt-7">{children}</div>
      </div>
      <p className="text-[11px] text-muted-foreground">InterviewAI is an AI-powered interview practice platform. Your account and interview records are saved in our database.</p>
    </section>
    <aside className="relative hidden flex-col justify-between overflow-hidden border-l border-border bg-muted/60 p-10 lg:flex xl:p-14">
      <div className="relative z-10 max-w-[520px]"><div className="mb-10 inline-flex items-center gap-2 border border-border bg-card px-3 py-1.5 text-xs font-medium"><span className="size-1.5 rounded-full bg-success" />Your private practice space</div><p className="text-[32px] font-semibold leading-[1.25]">Small steps make the next conversation feel more familiar.</p><p className="mt-4 max-w-md text-sm leading-6 text-muted-foreground">Practice at your own pace. Your demo workspace keeps interviews, notes, and reports together on this device.</p></div>
      <div className="relative z-10 mt-12 max-w-[520px] border border-border bg-card p-5 shadow-sm"><div className="flex items-center gap-3"><div className="grid size-10 place-items-center rounded-md bg-accent text-accent-foreground"><AudioLines className="size-5" /></div><div><p className="text-sm font-semibold">A focused session</p><p className="text-xs text-muted-foreground">Voice or text · Your choice</p></div></div><div className="mt-5 space-y-3">{["Questions shaped around your role", "Clear notes after every session", "No hiring decisions or personality scoring"].map((item) => <div key={item} className="flex items-center gap-2.5 text-xs text-muted-foreground"><Check className="size-3.5 text-success" />{item}</div>)}</div><div className="mt-5 flex items-center gap-2 border-t border-border pt-4 text-[11px] text-muted-foreground"><ShieldCheck className="size-3.5 text-success" />Practice data stays in this browser</div></div>
      <div className="absolute -right-16 top-24 size-72 border border-primary/10 bg-primary/5" aria-hidden="true" />
    </aside>
  </main>;
}