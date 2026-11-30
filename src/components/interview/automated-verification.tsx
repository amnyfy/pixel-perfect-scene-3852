import {
  useEffect,
  useRef,
  useState,
  type RefObject,
} from "react";

import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";

import {
  automatedVerification,
  type ChallengeState,
} from "@/services/automated-verification";

interface Props {
  interviewId: string;
  videoRef: RefObject<HTMLVideoElement | null>;
  cameraReady: boolean;
  onPassed: (passed: boolean) => void;
}

const instructions = {
  forward: "Face directly toward the camera.",
  image_left: "Turn toward the right side of your mirrored preview.",
  image_right: "Turn toward the left side of your mirrored preview.",
};

export function AutomatedVerification({
  interviewId,
  videoRef,
  cameraReady,
  onPassed,
}: Props) {
  const [challenge, setChallenge] =
    useState<ChallengeState | null>(null);

  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const generation = useRef(0);

  useEffect(() => {
    if (!cameraReady) {
      generation.current++;
      setChallenge(null);
      setBusy(false);
      onPassed(false);
    }
  }, [cameraReady, onPassed]);

  useEffect(() => {
    return () => {
      generation.current++;
      onPassed(false);
    };
  }, [onPassed]);

  async function start() {
    if (!cameraReady || busy) return;

    const requestId = ++generation.current;

    setBusy(true);
    setChallenge(null);
    setError("");
    onPassed(false);

    try {
      const result =
        await automatedVerification.start(interviewId);

      if (requestId === generation.current) {
        setChallenge(result);
      }
    } catch (err) {
      if (requestId === generation.current) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to start verification."
        );
      }
    } finally {
      if (requestId === generation.current) {
        setBusy(false);
      }
    }
  }

  const challengeId = challenge?.challenge_id;
  const passed = challenge?.passed ?? false;

  useEffect(() => {
    if (!cameraReady || !challengeId || passed) {
      return;
    }

    let cancelled = false;

    let timer: ReturnType<typeof setTimeout>;

    const controller = new AbortController();

    const canvas = document.createElement("canvas");

    async function sample() {
      if (cancelled) return;

      try {
        const video = videoRef.current;
        const context = canvas.getContext("2d");

        if (
          !video ||
          !context ||
          video.readyState < 2 ||
          !video.videoWidth
        ) {
          throw new Error("Camera frame unavailable.");
        }

        canvas.width = 640;
        canvas.height = Math.round(
          640 * video.videoHeight / video.videoWidth
        );

        context.drawImage(
          video,
          0,
          0,
          canvas.width,
          canvas.height
        );

        const frame = await new Promise<Blob | null>(
          resolve => canvas.toBlob(
            resolve,
            "image/jpeg",
            0.7
          )
        );

        if (cancelled) return;

        if (!frame) {
          throw new Error("Frame capture failed.");
        }

        const result =
          await automatedVerification.sample(
            interviewId,
            challengeId!,
            frame,
            controller.signal
          );

        if (cancelled) return;

        setChallenge(result);

        if (result.passed) {
          onPassed(true);
          return;
        }

        timer = setTimeout(
          () => void sample(),
          1500
        );

      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Verification failed."
          );

          setChallenge(null);
          onPassed(false);
        }
      }
    }

    timer = setTimeout(
      () => void sample(),
      500
    );

    return () => {
      cancelled = true;
      controller.abort();
      clearTimeout(timer);
    };
  }, [
    interviewId,
    videoRef,
    cameraReady,
    challengeId,
    passed,
    onPassed,
  ]);

  useEffect(() => {
    if (!passed) return;

    const timer = setTimeout(() => {
      setChallenge(null);
      onPassed(false);
      setError("Verification expired. Please repeat.");
    }, 110000);

    return () => clearTimeout(timer);
  }, [passed, onPassed]);

  return (
    <section className="space-y-4 rounded-xl border p-5">
      <h3 className="font-semibold">
        Automated presence verification
      </h3>

      <p className="text-sm text-muted-foreground">
        Complete the randomized camera movement challenge.
        This checks camera presence, not personal identity.
      </p>

      {!cameraReady ? (
        <p className="text-sm text-amber-600">
          Keep one face visible in the camera.
        </p>
      ) : passed ? (
        <p className="rounded-md bg-green-500/10 p-3 text-green-600">
          Presence verification completed.
        </p>
      ) : challenge ? (
        <>
          <Progress
            value={
              challenge.step /
              challenge.total_steps * 100
            }
          />

          <p className="text-sm">
            Step {challenge.step + 1} of{" "}
            {challenge.total_steps}
          </p>

          <p className="text-lg font-semibold">
            {challenge.instruction
              ? instructions[challenge.instruction]
              : ""}
          </p>

          <p className="text-sm text-muted-foreground">
            Hold the position until the next instruction.
          </p>
        </>
      ) : (
        <Button
          type="button"
          disabled={busy}
          onClick={() => void start()}
        >
          {busy
            ? "Preparing..."
            : "Start presence verification"}
        </Button>
      )}

      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
    </section>
  );
}
