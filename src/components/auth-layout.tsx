import type { ReactNode } from "react";
import { Link } from "@tanstack/react-router";
import {
  BrainCircuit,
  AudioLines,
  ShieldCheck,
  ArrowLeft,
  Sparkles,
} from "lucide-react";

interface AuthLayoutProps {
  eyebrow?: string;
  title: string;
  description?: string;
  children: ReactNode;
}

export function AuthLayout({
  eyebrow,
  title,
  description,
  children,
}: AuthLayoutProps) {
  return (
    <main className="premium-auth">
      <aside className="premium-auth-showcase">
        <Link to="/" className="landing-brand">
          <span className="landing-brand-icon">
            <BrainCircuit className="size-5" />
          </span>
          InterviewAI
        </Link>

        <div className="premium-auth-story">
          <span className="landing-kicker">
            <Sparkles className="size-4" />
            Prepare with confidence
          </span>

          <div className="landing-orb">
            <AudioLines className="size-12" />
          </div>

          <h2>
            A better way to
            <span className="block">prepare for what's next.</span>
          </h2>

          <p className="text-sm leading-relaxed text-muted-foreground">
            Personalized interviews, natural voice interaction
            and structured practice feedback.
          </p>
        </div>

        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <ShieldCheck className="size-4" />
          Your personal interview preparation workspace
        </div>
      </aside>

      <section className="premium-auth-content">
        <div className="premium-auth-form">
          <Link to="/"
                className="premium-auth-back">
            <ArrowLeft className="size-4" />
            Back to home
          </Link>

          <div className="premium-auth-heading">
            {eyebrow && (
              <p className="landing-kicker">{eyebrow}</p>
            )}

            <h1>{title}</h1>

            {description && (
              <p className="text-sm leading-relaxed text-muted-foreground">
                {description}
              </p>
            )}
          </div>

          {children}
        </div>
      </section>
    </main>
  );
}
