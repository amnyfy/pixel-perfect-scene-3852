import { useEffect, useRef, useState } from "react";
import {
  Volume2,
  VolumeX,
  Loader2,
  Square,
  RotateCcw,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import type { AudioCoordinator } from "@/lib/audio-coordinator";
import { audioService } from "@/services/audio-service";

interface QuestionPlayerProps {
  interviewId: string;
  questionId: string;
  autoPlay?: boolean;
  disabled?: boolean;
  coordinator: AudioCoordinator;
  onBusyChange: (busy: boolean) => void;
}

type PlaybackStatus =
  | "idle"
  | "loading"
  | "playing"
  | "ready"
  | "error";

export function QuestionPlayer({
  interviewId,
  questionId,
  autoPlay = false,
  disabled = false,
  coordinator,
  onBusyChange,
}: QuestionPlayerProps) {
  const [status, setStatus] =
    useState<PlaybackStatus>("idle");

  const [error, setError] = useState("");

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const urlRef = useRef<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  const generation = useRef(0);
  const busyRef = useRef(false);
  const releaseRef = useRef<(() => void) | null>(null);
  const autoAttempted = useRef(false);

  function releasePlayback() {
    releaseRef.current?.();
    releaseRef.current = null;
    busyRef.current = false;
    onBusyChange(false);
  }

  function stopPlayback() {
    generation.current++;

    controllerRef.current?.abort();
    controllerRef.current = null;

    const audio = audioRef.current;

    if (audio) {
      audio.onended = null;
      audio.onerror = null;
      audio.pause();
      audio.currentTime = 0;
    }

    releasePlayback();
  }

  function cleanup() {
    stopPlayback();

    if (audioRef.current) {
      audioRef.current.removeAttribute("src");
      audioRef.current.load();
      audioRef.current = null;
    }

    if (urlRef.current) {
      URL.revokeObjectURL(urlRef.current);
      urlRef.current = null;
    }
  }

  function stop() {
    stopPlayback();
    setStatus(urlRef.current ? "ready" : "idle");
    setError("");
  }

  async function play() {
    if (disabled || busyRef.current) return;

    stopPlayback();

    const release = coordinator.acquire("playback");

    if (!release) return;

    releaseRef.current = release;

    const current = generation.current;

    busyRef.current = true;
    onBusyChange(true);
    setError("");

    try {
      if (!urlRef.current) {
        setStatus("loading");

        const controller = new AbortController();

        controllerRef.current = controller;

        const blob = await audioService.getQuestionAudio(
          interviewId,
          questionId,
          controller.signal
        );

        if (generation.current !== current) return;

        urlRef.current = URL.createObjectURL(blob);

        controllerRef.current = null;
      }

      if (!audioRef.current) {
        audioRef.current = new Audio(urlRef.current);
      }

      const audio = audioRef.current;

      audio.currentTime = 0;

      audio.onended = () => {
        if (generation.current !== current) return;

        releasePlayback();
        setStatus("ready");
      };

      audio.onerror = () => {
        if (generation.current !== current) return;

        cleanup();

        setError("Unable to play question audio.");
        setStatus("error");
      };

      await audio.play();

      if (generation.current !== current) return;

      setStatus("playing");

    } catch (err) {
      if (generation.current !== current) return;

      releasePlayback();

      if (
        err instanceof DOMException &&
        err.name === "NotAllowedError"
      ) {
        setError(
          "Automatic playback was blocked. Click Listen to question."
        );

        setStatus("ready");
        return;
      }

      cleanup();

      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate question audio."
      );

      setStatus("error");
    }
  }

  useEffect(() => {
    cleanup();

    setStatus("idle");
    setError("");

    autoAttempted.current = false;

    return () => cleanup();
  }, [interviewId, questionId, autoPlay]);

  useEffect(() => {
    if (
      autoPlay &&
      !disabled &&
      !autoAttempted.current &&
      !coordinator.current()
    ) {
      autoAttempted.current = true;
      void play();
    }
  }, [interviewId, questionId, autoPlay, disabled]);

  useEffect(() => {
    if (disabled) {
      stop();
    }
  }, [disabled]);

  const loading = status === "loading";
  const playing = status === "playing";

  return (
    <div className="space-y-2 rounded-xl border border-border bg-muted/20 p-3">
      <div className="flex flex-wrap items-center gap-3">

        <Button
          type="button"
          variant="outline"
          disabled={disabled || loading || playing}
          onClick={() => void play()}
          className="gap-2"
        >
          {loading ? (
            <>
              <Loader2 className="size-4 animate-spin" />
              Generating voice...
            </>
          ) : status === "ready" ? (
            <>
              <RotateCcw className="size-4" />
              Replay question
            </>
          ) : (
            <>
              <Volume2 className="size-4" />
              Listen to question
            </>
          )}
        </Button>

        {(playing || loading) && (
          <Button
            type="button"
            variant="outline"
            onClick={stop}
            className="gap-2"
          >
            <Square className="size-4" />
            Stop
          </Button>
        )}

        {playing && (
          <span
            role="status"
            className="flex items-center gap-2 text-sm text-primary"
          >
            <Volume2 className="size-4 animate-pulse" />
            AI interviewer speaking
          </span>
        )}

      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 text-sm text-muted-foreground"
        >
          <VolumeX className="mt-0.5 size-4 shrink-0" />

          <div>
            <p>{error}</p>

            <p className="mt-1 text-xs">
              You can still read the question and type your answer.
            </p>
          </div>
        </div>
      )}

      <p className="text-xs text-muted-foreground">
        AI-generated voice powered by local Piper TTS.
      </p>
    </div>
  );
}
