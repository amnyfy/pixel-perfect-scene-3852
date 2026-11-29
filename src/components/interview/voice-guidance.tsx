import { ShieldCheck } from "lucide-react";

export function VoiceGuidance() {
  return (
    <div className="flex items-start gap-2 rounded-lg bg-muted/50 p-3">
      <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-primary" />

      <div className="space-y-1">
        <p className="text-xs font-medium">
          Local AI voice processing
        </p>

        <p className="text-xs text-muted-foreground">
          Your microphone recording is processed
          by the self-hosted speech recognition
          service. Review the transcription before
          submitting your answer.
        </p>

        <p className="text-xs text-muted-foreground">
          You can also answer using your keyboard.
        </p>
      </div>
    </div>
  );
}
