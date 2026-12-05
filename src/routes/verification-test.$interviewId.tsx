import { createFileRoute } from "@tanstack/react-router";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { Button } from "@/components/ui/button";

import {
  PassiveVerification,
} from "@/components/interview/passive-verification";

export const Route = createFileRoute(
  "/verification-test/$interviewId"
)({
  component: VerificationTestPage,
});

function VerificationTestPage() {
  const { interviewId } = Route.useParams();

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const generation = useRef(0);

  const [cameraReady, setCameraReady] = useState(false);
  const [starting, setStarting] = useState(false);
  const [passed, setPassed] = useState(false);
  const [error, setError] = useState("");

  const onPassed = useCallback(
    (value: boolean) => setPassed(value),
    [],
  );

  const stopCamera = useCallback(() => {
    generation.current++;

    streamRef.current?.getTracks().forEach(
      track => track.stop()
    );

    streamRef.current = null;

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setCameraReady(false);
    setPassed(false);
    setStarting(false);
  }, []);

  useEffect(() => {
    return stopCamera;
  }, [stopCamera]);

  async function startCamera() {
    if (starting || cameraReady) return;

    const current = ++generation.current;

    setStarting(true);
    setError("");

    try {
      const stream =
        await navigator.mediaDevices.getUserMedia({
          video: {
            width: { ideal: 640 },
            height: { ideal: 480 },
            facingMode: "user",
          },
          audio: false,
        });

      if (current !== generation.current) {
        stream.getTracks().forEach(
          track => track.stop()
        );
        return;
      }

      streamRef.current = stream;

      if (!videoRef.current) {
        stopCamera();
        return;
      }

      stream.getVideoTracks().forEach(track => {
        track.onended = stopCamera;
      });

      videoRef.current.srcObject = stream;

      await videoRef.current.play();

      if (current === generation.current) {
        setCameraReady(true);
      }

    } catch (error) {
      if (current !== generation.current) return;

      stopCamera();

      setError(
        error instanceof Error
          ? error.message
          : "Camera unavailable."
      );

    } finally {
      if (current === generation.current) {
        setStarting(false);
      }
    }
  }

  return (
    <main className="mx-auto max-w-2xl space-y-5 p-6">
      <div>
        <h1 className="text-2xl font-semibold">
          InterviewAI verification
        </h1>

        <p className="text-sm text-muted-foreground">
          Development preview. This page does not
          authorize or start an interview.
        </p>
      </div>

      <video
        ref={videoRef}
        autoPlay
        playsInline
        muted
        className="aspect-video w-full rounded-xl bg-black object-cover"
        style={{ transform: "scaleX(-1)" }}
      />

      <div className="flex gap-2">
        <Button
          disabled={starting || cameraReady}
          onClick={() => void startCamera()}
        >
          {starting ? "Starting..." : "Enable camera"}
        </Button>

        <Button
          variant="outline"
          disabled={!cameraReady && !starting}
          onClick={stopCamera}
        >
          Stop camera
        </Button>
      </div>

      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}

      <PassiveVerification
        key={interviewId}
        interviewId={interviewId}
        videoRef={videoRef}
        cameraReady={cameraReady}
        onPassed={onPassed}
      />

      <div className="rounded-lg border p-4">
        <p className="font-medium" aria-live="polite">
          {passed
            ? "All readiness checks passed."
            : "Verification pending."}
        </p>
      </div>
    </main>
  );
}
