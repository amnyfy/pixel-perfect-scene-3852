import { Link, createFileRoute } from "@tanstack/react-router";
import {
  ArrowRight,
  AudioLines,
  BrainCircuit,
  CalendarDays,
  ChartNoAxesCombined,
  FileText,
  ShieldCheck,
  Sparkles,
  Mic,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { routeMeta } from "@/lib/route-meta";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: routeMeta(
      "Prepare with confidence",
      "Personalized AI interview practice, voice interaction and structured assessments."
    ),
  }),
  component: LandingPage,
});

const features = [
  {
    icon: BrainCircuit,
    title: "Adaptive AI interviews",
    description:
      "Practice with questions tailored to your selected role, experience and job requirements.",
  },
  {
    icon: Mic,
    title: "Natural voice interaction",
    description:
      "Listen to your interviewer and respond using voice or text.",
  },
  {
    icon: FileText,
    title: "Job-specific preparation",
    description:
      "Upload a job description to personalize your interview experience.",
  },
  {
    icon: ChartNoAxesCombined,
    title: "Structured assessments",
    description:
      "Review your responses, provisional feedback and areas for improvement.",
  },
  {
    icon: ShieldCheck,
    title: "Focused interview environment",
    description:
      "Practice with camera presence checks and session integrity observations.",
  },
  {
    icon: CalendarDays,
    title: "Your preparation workspace",
    description:
      "Schedule interviews, resume saved sessions and revisit previous reports.",
  },
];

function LandingPage() {
  const { user, ready } = useAuth();

  return (
    <div className="premium-landing">
      <header className="landing-navigation">
        <Link to="/" className="landing-brand">
          <span className="landing-brand-icon">
            <BrainCircuit className="size-5" />
          </span>
          InterviewAI
        </Link>

        <nav aria-label="Main navigation"
             className="flex items-center gap-2">
          {ready && user ? (
            <Button asChild>
              <Link to="/dashboard">Dashboard</Link>
            </Button>
          ) : (
            <>
              <Button asChild variant="ghost">
                <Link to="/login">Sign in</Link>
              </Button>
              <Button asChild>
                <Link to="/register">Get started</Link>
              </Button>
            </>
          )}
        </nav>
      </header>

      <main className="landing-main">
        <section className="landing-hero">
          <div className="landing-hero-copy">
            <span className="landing-kicker">
              <Sparkles className="size-3.5" />
              AI-powered interview preparation
            </span>

            <h1>
              Your next opportunity.
              <span> Meet it prepared.</span>
            </h1>

            <p className="landing-description">
              Build confidence through personalized AI interviews,
              natural voice conversations and meaningful feedback.
              Practice on your terms.
            </p>

            <div className="flex flex-wrap gap-3">
              <Button asChild size="lg">
                {ready && user ? (
                  <Link to="/dashboard">
                    Open workspace
                    <ArrowRight className="ml-2 size-4" />
                  </Link>
                ) : (
                  <Link to="/register">
                    Start practicing
                    <ArrowRight className="ml-2 size-4" />
                  </Link>
                )}
              </Button>

              <Button asChild variant="outline" size="lg">
                <a href="#features">Explore features</a>
              </Button>
            </div>

            <p className="text-xs text-muted-foreground">
              Local AI-powered practice · Voice and text · Saved reports
            </p>
          </div>

          <div className="landing-demo" aria-label="Illustrative interview preview">
            <div className="landing-demo-top">
              <span className="landing-demo-dot" />
              <span>Interview workspace preview</span>
              <span className="ml-auto">Illustration</span>
            </div>

            <div className="landing-demo-stage">
              <div className="landing-orb">
                <AudioLines className="size-12" />
              </div>

              <p className="font-semibold">AI Interviewer</p>

              <p className="text-sm text-muted-foreground">
                Your personal practice partner
              </p>
            </div>

            <div className="landing-demo-question">
              <p className="text-xs font-medium text-muted-foreground">
                EXAMPLE QUESTION
              </p>

              <p className="mt-2 text-base leading-relaxed">
                How would you approach solving a complex
                problem with limited information?
              </p>
            </div>

            <div className="landing-demo-controls">
              <span className="landing-demo-mic">
                <Mic className="size-5" />
              </span>
              <span className="text-sm">
                Hold Space to speak during an interview
              </span>
            </div>
          </div>
        </section>

        <section id="features" className="landing-features">
          <div className="landing-section-heading">
            <p className="landing-kicker">THE EXPERIENCE</p>
            <h2>Everything you need to prepare.</h2>
            <p className="text-muted-foreground">
              One workspace for focused interview practice.
            </p>
          </div>

          <div className="landing-feature-grid">
            {features.map((feature) => (
              <article key={feature.title}
                       className="landing-feature">
                <span className="landing-feature-icon">
                  <feature.icon className="size-5" />
                </span>
                <h3 className="font-semibold">{feature.title}</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {feature.description}
                </p>
              </article>
            ))}
          </div>
        </section>

        <section className="landing-cta">
          <h2>Make your next interview feel familiar.</h2>

          <p className="text-muted-foreground">
            Prepare, practice, reflect and improve.
          </p>

          <Button asChild size="lg">
            {ready && user ? (
              <Link to="/dashboard">Open workspace</Link>
            ) : (
              <Link to="/register">Create your account</Link>
            )}
          </Button>
        </section>
      </main>

      <footer className="landing-footer">
        <span>InterviewAI</span>
        <span>
          AI-assisted practice. Not a validated hiring assessment.
        </span>
      </footer>
    </div>
  );
}
