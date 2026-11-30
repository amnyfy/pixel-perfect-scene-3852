import { useCallback, useEffect, useRef, useState } from "react";

export type CameraStatus =
  | "idle"
  | "requesting"
  | "active"
  | "disconnected"
  | "error";

export function useWebcam() {
  const [status, setStatus] = useState<CameraStatus>("idle");
  const [error, setError] = useState("");
  const [stream, setStream] = useState<MediaStream | null>(null);

  const streamRef = useRef<MediaStream | null>(null);
  const generation = useRef(0);
  const requesting = useRef(false);

  const release = useCallback(() => {
    generation.current += 1;
    requesting.current = false;

    const current = streamRef.current;
    streamRef.current = null;

    current?.getTracks().forEach((track) => {
      track.onended = null;
      track.stop();
    });
  }, []);

  const stop = useCallback(() => {
    release();
    setStream(null);
    setStatus("idle");
    setError("");
  }, [release]);

  const start = useCallback(async () => {
    if (requesting.current || streamRef.current) return;

    if (
      !window.isSecureContext ||
      !navigator.mediaDevices?.getUserMedia
    ) {
      setStatus("error");
      setError("Camera access requires localhost or HTTPS.");
      return;
    }

    const requestId = ++generation.current;
    requesting.current = true;

    setStatus("requesting");
    setError("");

    try {
      const media = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: "user",
          width: { ideal: 640 },
          height: { ideal: 480 },
          frameRate: { ideal: 15, max: 24 },
        },
      });

      if (requestId !== generation.current) {
        media.getTracks().forEach((track) => track.stop());
        return;
      }

      streamRef.current = media;

      media.getVideoTracks().forEach((track) => {
        track.onended = () => {
          if (streamRef.current !== media) return;

          release();
          setStream(null);
          setStatus("disconnected");
          setError("Camera disconnected. Please reconnect.");
        };
      });

      setStream(media);
      setStatus("active");
    } catch (err) {
      if (requestId !== generation.current) return;

      setStatus("error");

      if (err instanceof DOMException) {
        if (err.name === "NotAllowedError") {
          setError("Camera permission denied. Allow camera access.");
        } else if (err.name === "NotFoundError") {
          setError("No camera was found.");
        } else if (err.name === "NotReadableError") {
          setError("Camera unavailable or in use by another application.");
        } else {
          setError(err.message || "Unable to access camera.");
        }
      } else {
        setError("Unable to access camera.");
      }
    } finally {
      if (requestId === generation.current) {
        requesting.current = false;
      }
    }
  }, [release]);

  useEffect(() => {
    return release;
  }, [release]);

  return {
    stream,
    status,
    error,
    start,
    stop,
  };
}
