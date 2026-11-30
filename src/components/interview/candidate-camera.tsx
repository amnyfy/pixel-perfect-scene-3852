import { AutomatedVerification } from "@/components/interview/automated-verification";
import { useFaceMonitor } from "@/hooks/use-face-monitor";
import { FaceMonitorStatus } from "@/components/interview/face-monitor-status";
import { useEffect, useRef } from "react";
import { Camera, CameraOff, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useWebcam } from "@/hooks/use-webcam";

interface CandidateCameraProps {
  requireVerification: boolean;
  onVerificationPassed: (passed: boolean) => void;
  interviewId: string;
  onCameraStatusChange: (active: boolean) => void;
}

export function CandidateCamera({
  requireVerification,
  onVerificationPassed,
  interviewId,
  onCameraStatusChange,
}: CandidateCameraProps) {
  const videoRef = useRef<HTMLVideoElement>(null);

  const {
    stream,
    status,
    error,
    start,
  } = useWebcam();

  useEffect(() => {
    const video = videoRef.current;

    if (!video) return;

    video.srcObject = stream;

    if (stream) {
      void video.play().catch(() => {});
    }

    return () => {
      video.srcObject = null;
    };
  }, [stream]);

  const active = status === "active";

  const monitoring = useFaceMonitor(
    interviewId,
    videoRef,
    active
  );

  const cameraReady =
    active && monitoring.status === "single_face";

  useEffect(() => {
    void start();
  }, [start]);

  useEffect(() => {
    onCameraStatusChange(cameraReady);

    return () => {
      onCameraStatusChange(false);
    };
  }, [cameraReady, onCameraStatusChange]);
  const requesting = status === "requesting";

  return (
    <section className="space-y-4 border border-border bg-card p-5">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-semibold">
          <Camera className="size-5 text-primary" />
          Candidate camera
        </h2>

        <span
          role="status"
          className={
            active
              ? "text-xs font-medium text-green-600"
              : "text-xs text-muted-foreground"
          }
        >
          {active ? "Camera active" : "Camera inactive"}
        </span>
      </div>

      <div className="relative aspect-video overflow-hidden rounded-md bg-black">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          aria-label="Candidate webcam preview"
          className="h-full w-full object-contain"
          style={{ transform: "scaleX(-1)" }}
        />

        {!active && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 text-white">
            {requesting ? (
              <Loader2 className="size-8 animate-spin" />
            ) : (
              <CameraOff className="size-8" />
            )}

            <p className="text-sm">
              {requesting
                ? "Waiting for camera permission..."
                : "Camera is not active"}
            </p>
          </div>
        )}
      </div>

      {requireVerification && (
        <AutomatedVerification
          interviewId={interviewId}
          videoRef={videoRef}
          cameraReady={cameraReady}
          onPassed={onVerificationPassed}
        />
      )}

      <FaceMonitorStatus
        status={monitoring.status}
        faceCount={monitoring.faceCount}
      />

      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="flex flex-wrap gap-2">
        {!active && (
          <Button
            type="button"
            disabled={requesting}
            onClick={() => void start()}
          >
            <Camera className="mr-2 size-4" />
            {requesting ? "Connecting..." : "Enable camera"}
          </Button>
        )}


      </div>

      <p className="text-xs text-muted-foreground">
        Camera access is required throughout the interview. Periodic camera frames are sent to the local server for analysis. Continuous video is not recorded.
      </p>
    </section>
  );
}
