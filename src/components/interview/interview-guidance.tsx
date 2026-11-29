import {
  Info,
  Mic,
  ShieldCheck,
} from "lucide-react";

export function InterviewGuidance() {
  return (
    <aside className="rounded-xl border bg-card p-4 space-y-3">
      <div className="flex items-center gap-2">
        <Info className="h-4 w-4 text-primary" />
        <h3 className="text-sm font-semibold">
          Interview guidelines
        </h3>
      </div>

      <div className="space-y-3 text-sm text-muted-foreground">
        <p>
          Answer each question clearly and provide
          practical examples where appropriate.
        </p>

        <div className="flex items-start gap-2">
          <Mic className="mt-0.5 h-4 w-4 shrink-0" />
          <p>
            You can type your answer or record it
            using your microphone. Review the
            transcription before submitting.
          </p>
        </div>

        <div className="flex items-start gap-2">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
          <p>
            Successfully submitted answers are saved.
            Unsubmitted drafts may be lost if you
            refresh or leave the page.
          </p>
        </div>
      </div>
    </aside>
  );
}
