import { useEffect, useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import {
  ArrowLeft,
  UploadCloud,
  Sparkles,
  Loader2,
  FileText,
  CheckCircle2,
} from "lucide-react";

import { AppShell, PageTitle } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { localAI, type JDAnalysis } from "@/services/local-ai";
import { sessionService } from "@/services/session-service";
import { useAuth } from "@/contexts/auth-context";

export const Route = createFileRoute("/prep/$interviewId")({
  component: PreparationPage,
});

function PreparationPage() {
  const { interviewId } = Route.useParams();

  const [jd, setJd] = useState("");
  const [fileName, setFileName] = useState("");
  const [analysis, setAnalysis] = useState<JDAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [error, setError] = useState("");

  const { user, ready } = useAuth();
  const [restoring, setRestoring] = useState(true);
  const [started, setStarted] = useState(false);
  const [status, setStatus] = useState("");

  const busy = loading || extracting || restoring;

  useEffect(() => {
    let active = true;

    setRestoring(true);
    setJd("");
    setAnalysis(null);
    setFileName("");
    setStarted(false);
    setStatus("");
    setError("");

    if (!ready) return;

    if (!user) {
      setRestoring(false);
      return;
    }

    sessionService.get(interviewId)
      .then((session) => {
        if (!active) return;

        setJd(session.jd ?? "");
        setAnalysis(session.analysis);
        setStarted(Boolean(session.startedAt));
        setStatus(session.status);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to restore preparation."
          );
        }
      })
      .finally(() => {
        if (active) setRestoring(false);
      });

    return () => {
      active = false;
    };
  }, [interviewId, user, ready]);

  async function uploadFile(file: File) {
    setError("");
    setAnalysis(null);
    setFileName("");

    if (file.size > 5 * 1024 * 1024) {
      setError("Maximum file size is 5 MB.");
      return;
    }

    setExtracting(true);

    try {
      const result = await localAI.extractJD(file);
      setJd(result.text);
      setFileName(file.name);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Upload failed."
      );
    } finally {
      setExtracting(false);
    }
  }

  async function analyzeJD() {
    setError("");
    setAnalysis(null);

    if (jd.trim().length < 20) {
      setError("Enter at least 20 characters.");
      return;
    }

    setLoading(true);

    try {
      const session = await sessionService.prepare(
        interviewId,
        jd.trim()
      );

      setJd(session.jd ?? jd.trim());
      setAnalysis(session.analysis);
      setStatus(session.status);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Analysis failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell title="Interview preparation">
      <PageTitle
        title="Prepare for your interview"
        description="Upload a job description to personalize your AI interview."
        action={
          <Button asChild variant="ghost">
            <Link to="/interviews">
              <ArrowLeft className="mr-2 size-4" />
              Back to interviews
            </Link>
          </Button>
        }
      />

      <div className="preparation-workspace">

        <div className="preparation-steps"
             aria-label="Interview preparation progress">

          {[
            {
              number: 1,
              title: "Configure",
              description: "Interview scheduled",
              complete: status === "scheduled"
                || status === "completed",
            },
            {
              number: 2,
              title: "Personalize",
              description: "Job description analysis",
              complete: Boolean(analysis),
            },
            {
              number: 3,
              title: "Interview",
              description: "AI practice session",
              complete: status === "completed",
            },
          ].map((step) => (
            <div
              key={step.number}
              className="preparation-step"
              data-complete={step.complete}
            >
              <span className="preparation-step-number">
                {step.complete
                  ? <CheckCircle2 className="size-5" />
                  : step.number}
              </span>

              <div className="min-w-0">
                <p className="text-sm font-semibold">
                  {step.title}
                </p>
                <p className="text-xs text-muted-foreground">
                  {step.description}
                </p>
              </div>
            </div>
          ))}
        </div>

        {restoring && (
          <div
            role="status"
            className="preparation-notice"
          >
            <Loader2 className="size-4 animate-spin" />
            Restoring your saved interview preparation...
          </div>
        )}

        {!restoring && started && status === "scheduled" && (
          <div className="preparation-notice">
            This interview has already started.
            Your saved preparation cannot be edited.
          </div>
        )}

        {!restoring && status === "completed" && (
          <div className="preparation-notice">
            This interview is completed.
            You can review its assessment report.
          </div>
        )}

        <section className="preparation-card space-y-5">
          <h2 className="flex items-center gap-2 font-semibold">
            <FileText className="size-5 text-primary" />
            Job description
          </h2>

          <div className="preparation-upload space-y-3 text-center">
            <UploadCloud className="mx-auto size-9 text-primary" />

            <p className="text-sm font-medium">
              Upload your job description
            </p>

            <Input
              type="file"
              accept=".pdf,.docx,.txt"
              disabled={busy || started || status !== "scheduled"}
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) void uploadFile(file);
              }}
            />

            <p className="text-xs text-muted-foreground">
              PDF, DOCX or TXT · Maximum 5 MB
              <span className="mt-1 block">
                Text-based documents only. Scanned PDFs are not supported.
              </span>
            </p>

            {extracting && (
              <p role="status"
                 className="flex items-center justify-center gap-2 text-sm">
                <Loader2 className="size-4 animate-spin" />
                Extracting document...
              </p>
            )}

            {fileName && (
              <p className="text-sm text-success">
                Uploaded: {fileName}
              </p>
            )}
          </div>

          <div className="space-y-2">
            <label htmlFor="jd" className="text-sm font-medium">
              Or paste your job description
            </label>

            <Textarea
              id="jd"
              rows={10}
              value={jd}
              maxLength={20000}
              disabled={busy || started || status !== "scheduled"}
              placeholder="Paste job title, skills, responsibilities and experience requirements..."
              onChange={(event) => {
                setJd(event.target.value);
                setAnalysis(null);
              }}
            />

            <p className="text-right text-xs text-muted-foreground">
              {jd.length}/20000 characters
            </p>
          </div>

          {error && (
            <div role="alert" className="border border-destructive/30 p-3 text-sm text-destructive">
              {error}
            </div>
          )}

          <Button
            className="w-full gap-2"
            disabled={
              busy ||
              started ||
              status !== "scheduled" ||
              jd.trim().length < 20
            }
            onClick={analyzeJD}
          >
            {loading ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Analyzing with local AI...
              </>
            ) : (
              <>
                <Sparkles className="size-4" />
                Analyze job description
              </>
            )}
          </Button>

          {loading && (
            <p role="status" className="text-center text-xs text-muted-foreground">
              Your local AI model is processing the document.
              This may take a few minutes.
            </p>
          )}
        </section>

        {analysis && (
          <section className="preparation-card space-y-6">
            <h2 className="flex items-center gap-2 font-semibold">
              <CheckCircle2 className="size-5 text-success" />
              AI analysis completed
            </h2>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="border border-border p-4">
                <p className="text-xs text-muted-foreground">
                  Job role
                </p>
                <p className="mt-2 font-semibold">
                  {analysis.role}
                </p>
              </div>

              <div className="border border-border p-4">
                <p className="text-xs text-muted-foreground">
                  Experience
                </p>
                <p className="mt-2 font-semibold">
                  {analysis.experience}
                </p>
              </div>
            </div>

            <div>
              <h3 className="mb-3 text-sm font-semibold">
                Required skills
              </h3>

              <div className="flex flex-wrap gap-2">
                {analysis.skills.map((skill, index) => (
                  <Badge key={index} variant="secondary">
                    {skill}
                  </Badge>
                ))}
              </div>
            </div>

            <div>
              <h3 className="mb-3 text-sm font-semibold">
                Responsibilities
              </h3>

              <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                {analysis.responsibilities.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>

            <div className="border border-border bg-muted/30 p-4 text-sm">
              <p className="mb-4">
                {status === "completed"
                  ? "Your interview assessment is available."
                  : started
                    ? "Continue your saved interview session."
                    : "Your preparation is saved. Continue to the interview room for the required environment checks."}
              </p>
              {status === "completed" ? (
                <Button asChild className="w-full">
                  <Link
                    to="/reports/$interviewId"
                    params={{ interviewId }}
                  >
                    View assessment report
                  </Link>
                </Button>
              ) : status === "scheduled" ? (
                <Button asChild className="w-full">
                  <Link
                    to="/interview/$interviewId"
                    params={{ interviewId }}
                  >
                    {started
                      ? "Resume interview"
                      : "Continue to interview room"}
                  </Link>
                </Button>
              ) : (
                <p className="text-sm text-muted-foreground">
                  This interview is no longer available to start.
                </p>
              )}
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
