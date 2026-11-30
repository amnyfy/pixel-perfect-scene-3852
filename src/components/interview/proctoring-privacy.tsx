import { Shield } from "lucide-react";

export function ProctoringPrivacy() {
  return (
    <section className="space-y-3 rounded-xl border p-4">
      <div className="flex items-center gap-2">
        <Shield className="size-5 text-primary" />

        <h3 className="font-semibold">
          Camera and monitoring privacy
        </h3>
      </div>

      <div className="space-y-2 text-sm text-muted-foreground">
        <p>
          Camera access is required for monitored
          interviews. Sample frames are processed by
          the configured vision server for face
          presence and movement detection.
        </p>

        <p>
          Continuous webcam video is not recorded
          by this monitoring implementation.
        </p>

        <p>
          Browser visibility, window focus, fullscreen
          and camera interruption signals may be
          stored with your interview.
        </p>

        <p>
          The movement challenge checks observable
          presence. It does not establish your
          personal identity.
        </p>

        <p>
          Security observations are not automatically
          used to deduct technical assessment marks.
        </p>
      </div>
    </section>
  );
}
