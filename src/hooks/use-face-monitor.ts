import { useEffect, useState, type RefObject } from "react";

import {
  visionService,
  type FaceStatus,
} from "@/services/vision-service";

export type MonitoringStatus =
  | FaceStatus
  | "checking"
  | "inactive"
  | "unavailable";

interface MonitorState {
  status: MonitoringStatus;
  faceCount: number;
}

export function useFaceMonitor(
  interviewId: string,
  videoRef: RefObject<HTMLVideoElement | null>,
  enabled: boolean
) {
  const [state, setState] = useState<MonitorState>({
    status: "inactive",
    faceCount: 0,
  });

  useEffect(() => {
    if (!enabled) {
      setState({
        status: "inactive",
        faceCount: 0,
      });

      return;
    }

    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let controller: AbortController | undefined;

    let previousStatus: FaceStatus | null = null;
    let consecutive = 0;

    const canvas = document.createElement("canvas");
    const context = canvas.getContext("2d");

    setState({
      status: "checking",
      faceCount: 0,
    });

    async function analyze() {
      if (cancelled) return;

      try {
        const video = videoRef.current;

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
          (resolve) => {
            canvas.toBlob(resolve, "image/jpeg", 0.7);
          }
        );

        if (cancelled) return;

        if (!frame) {
          throw new Error("Frame capture failed.");
        }

        controller = new AbortController();

        const timeout = setTimeout(
          () => controller?.abort(),
          12000
        );

        try {
          const result = await visionService.detect(
            interviewId,
            frame,
            controller.signal
          );

          if (cancelled) return;

          if (result.status === previousStatus) {
            consecutive += 1;
          } else {
            previousStatus = result.status;
            consecutive = 1;
          }

          if (
            result.status !== "single_face" ||
            consecutive >= 2
          ) {
            setState({
              status: result.status,
              faceCount: result.face_count,
            });
          }
        } finally {
          clearTimeout(timeout);
        }

      } catch {
        if (!cancelled) {
          previousStatus = null;
          consecutive = 0;

          setState({
            status: "unavailable",
            faceCount: 0,
          });
        }
      } finally {
        if (!cancelled) {
          timer = setTimeout(
            () => void analyze(),
            2000
          );
        }
      }
    }

    timer = setTimeout(() => void analyze(), 1000);

    return () => {
      cancelled = true;
      controller?.abort();

      if (timer !== undefined) {
        clearTimeout(timer);
      }
    };
  }, [interviewId, videoRef, enabled]);

  return state;
}
