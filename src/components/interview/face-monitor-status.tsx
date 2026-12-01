import {
  CheckCircle2,
  AlertTriangle,
  ScanFace,
} from "lucide-react";

import type {
  MonitoringStatus,
} from "@/hooks/use-face-monitor";

interface Props {
  status: MonitoringStatus;
  faceCount: number;
}

export function FaceMonitorStatus({
  status,
  faceCount,
}: Props) {
  if (status === "inactive") return null;

  const messages: Record<MonitoringStatus, string> = {
    inactive: "Monitoring inactive",
    checking: "Checking candidate presence...",
    single_face: "One face detected",
    no_face: "No face detected. Please face the camera.",
    multiple_faces: "Multiple faces detected.",
    unavailable: "Face monitoring unavailable. Retrying...",
  };

  const valid = status === "single_face";
  const checking = status === "checking";

  return (
    <div
      role="status"
      className={
        "flex items-center gap-2 rounded-lg border p-2.5 text-xs " +
        (
          valid
            ? "border-green-500/30 bg-green-500/10 text-success"
            : checking
              ? "border-border bg-muted"
              : "border-amber-500/30 bg-amber-500/10 text-warning"
        )
      }
    >
      {valid ? (
        <CheckCircle2 className="size-5 shrink-0" />
      ) : checking ? (
        <ScanFace className="size-5 shrink-0" />
      ) : (
        <AlertTriangle className="size-5 shrink-0" />
      )}

      <div>
        <p className="font-medium">
          {messages[status]}
        </p>

        {status === "multiple_faces" && (
          <p className="text-xs">
            Detected faces: {faceCount}
          </p>
        )}
      </div>
    </div>
  );
}
