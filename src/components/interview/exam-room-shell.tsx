import type { ReactNode } from "react";
import { Bot, Loader2, ShieldCheck } from "lucide-react";
import { Link } from "@tanstack/react-router";
import { useAuth } from "@/contexts/auth-context";
import { Button } from "@/components/ui/button";

interface ExamRoomShellProps {
  children: ReactNode;
  active: boolean;
  secure: boolean;
}

export function ExamRoomShell({
  children,
  active,
  secure,
}: ExamRoomShellProps) {
  const { user, ready } = useAuth();

  if (!ready) {
    return (
      <div className="grid min-h-dvh place-items-center bg-background">
        <Loader2 className="size-7 animate-spin text-primary" />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="grid min-h-dvh place-items-center bg-background p-6">
        <section className="premium-surface w-full max-w-md space-y-5 p-8 text-center">
          <ShieldCheck className="mx-auto size-10 text-primary" />
          <h1 className="text-xl font-semibold">
            Authentication required
          </h1>
          <p className="text-sm text-muted-foreground">
            Sign in to access your interview.
          </p>
          <Button asChild className="w-full">
            <Link to="/">Return to home</Link>
          </Button>
        </section>
      </div>
    );
  }

  return (
    <div className="exam-room workspace-background">
      <header className="exam-room-header">
        <div className="flex items-center gap-3">
          <div className="grid size-10 shrink-0 place-items-center rounded-xl bg-primary text-primary-foreground">
            <Bot className="size-6" />
          </div>

          <div>
            <h1 className="text-lg font-semibold tracking-tight">
              Interview<span className="text-primary">AI</span>
            </h1>
            <p className="text-xs text-muted-foreground">
              Live interview workspace
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {active ? (
            <div
              role="status"
              className={
                "flex items-center gap-2 rounded-full border px-3 py-2 text-xs " +
                (secure
                  ? "border-success/30 bg-success/10 text-success"
                  : "border-warning/30 bg-warning/10 text-warning")
              }
            >
              <span className="size-2 rounded-full bg-current" />
              {secure
                ? "Security checks satisfied"
                : "Security setup required"}
            </div>
          ) : (
            <Button asChild variant="outline" size="sm">
              <Link to="/interviews">My interviews</Link>
            </Button>
          )}
        </div>
      </header>

      <main className="exam-room-content">
        {children}
      </main>
    </div>
  );
}
