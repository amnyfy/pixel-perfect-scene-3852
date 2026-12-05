import {
  useEffect,
  useState,
} from "react";

import type { RefObject } from "react";

import {
  passkeyService,
} from "@/services/passkey-service";

import type {
  CameraObservation,
  VerificationReadiness,
} from "@/services/passkey-service";

export function usePassiveCamera(
  interviewId: string,
  videoRef: RefObject<HTMLVideoElement | null>,
  enabled: boolean,
) {
  const [observation, setObservation] =
    useState<CameraObservation | null>(null);

  const [readiness, setReadiness] =
    useState<VerificationReadiness | null>(null);

  const [error, setError] =
    useState<string | null>(null);

  useEffect(() => {
    setObservation(null);
    setReadiness(null);
    setError(null);

    if (!enabled) return;

    let stopped = false;

    let timer:
      ReturnType<typeof setTimeout> | undefined;

    const controller = new AbortController();

    const canvas =
      document.createElement("canvas");

    async function sample() {
      if (stopped) return;

      try {
        const video = videoRef.current;

        if (
          !video ||
          video.readyState < 2 ||
          !video.videoWidth ||
          document.visibilityState !== "visible"
        ) {
          setReadiness(null);
          return;
        }

        canvas.width = Math.min(
          video.videoWidth, 640
        );

        canvas.height = Math.round(
          video.videoHeight *
          canvas.width /
          video.videoWidth
        );

        const context =
          canvas.getContext("2d");

        if (!context) {
          throw new Error(
            "Camera processing unavailable."
          );
        }

        context.drawImage(
          video,
          0,
          0,
          canvas.width,
          canvas.height,
        );

        const image = await new Promise<Blob>(
          (resolve, reject) => {
            canvas.toBlob(
              (blob) => {
                if (blob) resolve(blob);
                else reject(
                  new Error(
                    "Camera frame unavailable."
                  )
                );
              },
              "image/jpeg",
              0.7,
            );
          }
        );

        if (stopped) return;

        const result =
          await passkeyService.observe(
            interviewId,
            image,
            controller.signal,
          );

        const status =
          await passkeyService.readiness(
            interviewId,
            controller.signal,
          );

        if (stopped) return;

        setObservation(result);
        setReadiness(status);
        setError(null);

      } catch (error) {
        if (stopped) return;

        setObservation(null);
        setReadiness(null);

        setError(
          error instanceof Error
            ? error.message
            : "Camera verification unavailable."
        );

      } finally {
        if (!stopped) {
          timer = setTimeout(sample, 1800);
        }
      }
    }

    function invalidate() {
      setReadiness(null);
    }

    document.addEventListener(
      "visibilitychange",
      invalidate,
    );

    void sample();

    return () => {
      stopped = true;

      controller.abort();

      if (timer) clearTimeout(timer);

      document.removeEventListener(
        "visibilitychange",
        invalidate,
      );
    };
  }, [interviewId, videoRef, enabled]);

  return {
    observation: enabled ? observation : null,
    readiness: enabled ? readiness : null,
    error: enabled ? error : null,
  };
}
