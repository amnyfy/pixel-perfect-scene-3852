import { useEffect, useRef, useState } from "react";
import { MAX_RECORDING_SECONDS } from "@/services/audio-service";

type RecordingStatus =
  | "idle"
  | "requesting"
  | "recording"
  | "stopping"
  | "recorded"
  | "error";

const MAX_AUDIO_BYTES = 10 * 1024 * 1024;

const SUPPORTED_TYPES = [
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/ogg;codecs=opus",
  "audio/mp4",
];

function selectMimeType(): string | undefined {
  return SUPPORTED_TYPES.find((type) =>
    MediaRecorder.isTypeSupported(type)
  );
}

function microphoneError(error: unknown): string {
  if (error instanceof DOMException) {
    switch (error.name) {
      case "NotAllowedError":
        return "Microphone permission denied. Allow microphone access in your browser.";

      case "NotFoundError":
        return "No microphone detected.";

      case "NotReadableError":
        return "Microphone unavailable. Close other applications using it.";

      case "SecurityError":
        return "Microphone access requires HTTPS or localhost.";
    }
  }

  return error instanceof Error
    ? error.message
    : "Unable to access the microphone.";
}

export function useAudioRecorder() {
  const [status, setStatus] =
    useState<RecordingStatus>("idle");

  const [seconds, setSeconds] = useState(0);
  const [recording, setRecording] =
    useState<Blob | null>(null);

  const [error, setError] = useState("");

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<number | null>(null);
  const generation = useRef(0);
  const busyRef = useRef(false);

  const supported =
    typeof window !== "undefined" &&
    window.isSecureContext &&
    typeof MediaRecorder !== "undefined" &&
    typeof navigator.mediaDevices?.getUserMedia === "function";

  function clearTimer() {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }

  function releaseMicrophone() {
    streamRef.current?.getTracks().forEach(
      (track) => {
        track.onended = null;
        track.stop();
      }
    );

    streamRef.current = null;
  }

  function cleanup() {
    generation.current++;

    clearTimer();

    const recorder = recorderRef.current;

    if (recorder) {
      recorder.ondataavailable = null;
      recorder.onstop = null;
      recorder.onerror = null;

      if (recorder.state !== "inactive") {
        recorder.stop();
      }
    }

    recorderRef.current = null;

    releaseMicrophone();

    busyRef.current = false;
  }

  useEffect(() => {
    return () => cleanup();
  }, []);

  function stop() {
    const recorder = recorderRef.current;

    if (!recorder) {
      if (busyRef.current) {
        reset();
      }
      return;
    }

    if (recorder.state !== "recording") {
      return;
    }

    clearTimer();
    setStatus("stopping");

    recorder.stop();
    releaseMicrophone();
  }

  function reset() {
    cleanup();

    setRecording(null);
    setSeconds(0);
    setError("");
    setStatus("idle");
  }

  async function start() {
    if (busyRef.current) return;

    if (!supported) {
      setError(
        "Audio recording is unavailable. Use a supported browser on HTTPS or localhost."
      );

      setStatus("error");
      return;
    }

    cleanup();

    const current = generation.current;

    busyRef.current = true;

    setRecording(null);
    setSeconds(0);
    setError("");
    setStatus("requesting");

    try {
      const stream =
        await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
          video: false,
        });

      if (generation.current !== current) {
        stream.getTracks().forEach(
          (track) => track.stop()
        );
        return;
      }

      streamRef.current = stream;

      for (const track of stream.getAudioTracks()) {
        track.onended = () => {
          if (generation.current !== current) return;

          cleanup();
          setError(
            "Microphone disconnected. Reconnect it and record again."
          );
          setStatus("error");
        };
      }

      const mimeType = selectMimeType();

      const recorder = new MediaRecorder(
        stream,
        mimeType
          ? {
              mimeType,
              audioBitsPerSecond: 64000,
            }
          : {
              audioBitsPerSecond: 64000,
            }
      );

      recorderRef.current = recorder;

      const chunks: Blob[] = [];
      let totalBytes = 0;

      recorder.ondataavailable = (event) => {
        if (generation.current !== current) return;

        if (event.data.size > 0) {
          chunks.push(event.data);
          totalBytes += event.data.size;
        }

        if (totalBytes > MAX_AUDIO_BYTES) {
          stop();
        }
      };

      recorder.onerror = () => {
        if (generation.current !== current) return;

        cleanup();

        setError("Recording failed. Please try again.");
        setStatus("error");
      };

      recorder.onstop = () => {
        if (generation.current !== current) return;

        clearTimer();
        releaseMicrophone();

        recorderRef.current = null;
        busyRef.current = false;

        const blob = new Blob(chunks, {
          type:
            recorder.mimeType ||
            chunks[0]?.type ||
            "",
        });

        if (!blob.size) {
          setError("Recording is empty. Please try again.");
          setStatus("error");
          return;
        }

        if (blob.size > MAX_AUDIO_BYTES) {
          setError("Recording exceeds the 10 MB limit.");
          setStatus("error");
          return;
        }

        if (!blob.type) {
          setError("Unable to identify the recording format.");
          setStatus("error");
          return;
        }

        setRecording(blob);
        setStatus("recorded");
      };

      recorder.start(250);

      setStatus("recording");

      const startedAt = performance.now();

      timerRef.current = window.setInterval(() => {
        if (generation.current !== current) return;

        const elapsed = Math.floor(
          (performance.now() - startedAt) / 1000
        );

        setSeconds(
          Math.min(elapsed, MAX_RECORDING_SECONDS)
        );

        if (elapsed >= MAX_RECORDING_SECONDS) {
          stop();
        }
      }, 250);

    } catch (err) {
      if (generation.current !== current) return;

      cleanup();

      setError(microphoneError(err));
      setStatus("error");
    }
  }

  return {
    supported,
    status,
    seconds,
    recording,
    error,
    start,
    stop,
    reset,
    isRecording: status === "recording",
    isRequesting: status === "requesting",
    isStopping: status === "stopping",
  };
}
