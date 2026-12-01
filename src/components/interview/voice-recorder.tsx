import { VoiceGuidance } from "@/components/interview/voice-guidance";
import { RecordingIndicator } from "@/components/interview/recording-indicator";
import { useEffect, useRef, useState } from "react";
import {
  isPushToTalkKey,
  isInteractiveTarget,
} from "@/lib/push-to-talk-policy";

import {
  Mic,
  MicOff,
  Square,
  Loader2,
  Trash2,
  AudioLines,
  CheckCircle2,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAudioRecorder } from "@/hooks/use-audio-recorder";
import type { AudioCoordinator } from "@/lib/audio-coordinator";

import {
  audioService,
  MAX_RECORDING_SECONDS,
} from "@/services/audio-service";

interface VoiceRecorderProps {
  interviewId: string;
  questionId: string;
  disabled?: boolean;
  coordinator: AudioCoordinator;
  onTranscript: (text: string) => void;
  onBusyChange: (busy: boolean) => void;
}

function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;

  return (
    String(minutes).padStart(2, "0") +
    ":" +
    String(remainder).padStart(2, "0")
  );
}

export function VoiceRecorder({
  interviewId,
  questionId,
  disabled = false,
  coordinator,
  onTranscript,
  onBusyChange,
}: VoiceRecorderProps) {

  const recorder = useAudioRecorder();

  const [transcribing, setTranscribing] =
    useState(false);

  const [transcribed, setTranscribed] =
    useState(false);

  const [error, setError] = useState("");

  const controllerRef =
    useRef<AbortController | null>(null);

  const generation = useRef(0);
  const requestLock = useRef(false);
  const spaceHeld = useRef(false);
  const autoTranscribe = useRef(false);
  const releaseRef = useRef<(() => void) | null>(null);

  function releaseOperation() {
    releaseRef.current?.();
    releaseRef.current = null;
  }

  const busy =
    recorder.isRequesting ||
    recorder.isRecording ||
    recorder.isStopping ||
    transcribing;

  useEffect(() => {
    if (!busy) {
      releaseOperation();
    }

    onBusyChange(busy);
  }, [busy, onBusyChange]);

  useEffect(() => {
    if (!disabled) return;

    spaceHeld.current = false;
    autoTranscribe.current = false;

    if (recorder.isRequesting) {
      recorder.reset();
      releaseOperation();
      onBusyChange(false);
      setError("Recording interrupted. Restore interview security.");
    } else if (recorder.isRecording) {
      recorder.stop();
      setError("Recording paused. Restore security before continuing.");
    }

    if (requestLock.current) {
      generation.current++;
      controllerRef.current?.abort();
      controllerRef.current = null;
      requestLock.current = false;
      setTranscribing(false);
      releaseOperation();
      onBusyChange(false);
      setError("Transcription interrupted. Your recording can be retried.");
    }
  }, [disabled, recorder.status]);

  useEffect(() => {
    return () => {
      generation.current++;
      controllerRef.current?.abort();
      controllerRef.current = null;
      releaseOperation();
      onBusyChange(false);
    };
  }, []);

  async function startRecording() {
    if (
      disabled ||
      busy ||
      requestLock.current ||
      recorder.recording ||
      !recorder.supported
    ) return;

    const release = coordinator.acquire("recording");

    if (!release) return;

    releaseRef.current = release;

    setError("");
    setTranscribed(false);

    onBusyChange(true);

    await recorder.start();
  }

  function discardRecording() {
    spaceHeld.current = false;
    autoTranscribe.current = false;
    generation.current++;

    controllerRef.current?.abort();
    controllerRef.current = null;

    requestLock.current = false;

    recorder.reset();
    releaseOperation();

    setError("");
    setTranscribing(false);
    setTranscribed(false);

    onBusyChange(false);
  }

  async function transcribeRecording() {
    if (
      disabled ||
      busy ||
      requestLock.current ||
      !recorder.recording
    ) {
      return;
    }

    const release = coordinator.acquire("transcription");

    if (!release) return;

    releaseRef.current = release;

    const current = ++generation.current;

    const controller = new AbortController();

    controllerRef.current = controller;
    requestLock.current = true;

    setTranscribing(true);
    setTranscribed(false);
    setError("");

    onBusyChange(true);

    try {
      const result = await audioService.transcribe(
        interviewId,
        questionId,
        recorder.recording,
        controller.signal
      );

      if (
        generation.current !== current ||
        controller.signal.aborted
      ) {
        return;
      }

      const text = result.transcript.trim();

      if (text.length > 4000) {
        throw new Error(
          "The transcription exceeds 4000 characters. Please record a shorter answer."
        );
      }

      onTranscript(text);

      setTranscribed(true);

      recorder.reset();

    } catch (err) {
      if (
        generation.current !== current ||
        controller.signal.aborted
      ) {
        return;
      }

      setError(
        err instanceof Error
          ? err.message
          : "Unable to transcribe your recording."
      );

    } finally {
      if (generation.current === current) {
        requestLock.current = false;
        controllerRef.current = null;
        releaseOperation();
        setTranscribing(false);
        onBusyChange(false);
      }
    }
  }

  useEffect(() => {
    function keyDown(event: KeyboardEvent) {
      if (
        disabled ||
        busy ||
        recorder.recording ||
        !recorder.supported ||
        spaceHeld.current ||
        coordinator.current() !== null ||
        !isPushToTalkKey(event) ||
        isInteractiveTarget(event.target) ||
        document.visibilityState !== "visible" ||
        !document.hasFocus()
      ) return;

      event.preventDefault();

      spaceHeld.current = true;
      autoTranscribe.current = true;

      void startRecording();
    }

    function keyUp(event: KeyboardEvent) {
      if (
        event.code !== "Space" ||
        !spaceHeld.current
      ) return;

      event.preventDefault();

      spaceHeld.current = false;
      recorder.stop();
    }

    function interrupt() {
      const operation = coordinator.current();

      spaceHeld.current = false;
      autoTranscribe.current = false;

      if (operation === "recording") {
        recorder.stop();
      }
    }

    function visibilityChanged() {
      if (document.hidden) interrupt();
    }

    function fullscreenChanged() {
      if (!document.fullscreenElement) interrupt();
    }

    window.addEventListener("keydown", keyDown);
    window.addEventListener("keyup", keyUp);
    window.addEventListener("blur", interrupt);

    document.addEventListener(
      "visibilitychange", visibilityChanged
    );

    document.addEventListener(
      "fullscreenchange", fullscreenChanged
    );

    return () => {
      window.removeEventListener("keydown", keyDown);
      window.removeEventListener("keyup", keyUp);
      window.removeEventListener("blur", interrupt);

      document.removeEventListener(
        "visibilitychange", visibilityChanged
      );

      document.removeEventListener(
        "fullscreenchange", fullscreenChanged
      );
    };
  });

  useEffect(() => {
    if (
      recorder.status === "error" ||
      recorder.status === "idle"
    ) {
      spaceHeld.current = false;
      autoTranscribe.current = false;
      return;
    }

    if (
      autoTranscribe.current &&
      recorder.status === "recorded" &&
      recorder.recording &&
      !disabled &&
      !busy &&
      coordinator.current() === null
    ) {
      autoTranscribe.current = false;
      spaceHeld.current = false;
      void transcribeRecording();
    }
  }, [
    recorder.status,
    recorder.recording,
    disabled,
    busy,
  ]);

  const displayError = error || recorder.error;

  if (!recorder.supported) {
    return (
      <div className="flex items-start gap-3 border border-border bg-muted/20 p-4">
        <MicOff className="mt-1 size-5 shrink-0" />

        <div className="space-y-1">
          <p className="text-sm font-medium">
            Microphone unavailable
          </p>

          <p className="text-xs text-muted-foreground">
            Use a supported browser on HTTPS or
            localhost, or type your answer below.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="exam-voice-panel">

      <div className="flex items-center gap-2">
        <Mic className="size-5 text-primary" />

        <h3 className="font-semibold">
          Voice answer
        </h3>
      </div>

      <p className="text-sm text-muted-foreground">
        Record your answer and convert it into text
        using local AI speech recognition.
      </p>

      <div
        role="status"
        className="rounded-xl border bg-background p-3"
      >
        <div className="flex items-center gap-3">
          {recorder.isRecording ? (
            <Mic className="size-6 text-destructive" />
          ) : (
            <MicOff className="size-6 text-muted-foreground" />
          )}

          <div>
            <p className="font-semibold">
              {recorder.isRecording
                ? "Microphone ON"
                : recorder.isRequesting
                  ? "Waiting for microphone permission"
                  : recorder.isStopping
                    ? "Finishing recording"
                    : "Microphone OFF"}
            </p>

            <p className="text-xs text-muted-foreground">
              {transcribing
                ? "Transcribing your answer..."
                : disabled
                  ? "Voice controls temporarily unavailable"
                  : "Hold SPACE to speak. Release to transcribe."}
            </p>
          </div>
        </div>

        <p className="mt-3 text-xs text-muted-foreground">
          Click outside the answer field before using
          the keyboard shortcut. Manual recording
          controls remain available below.
        </p>
      </div>

      <details className="exam-disclosure">
        <summary>Voice recording instructions</summary>
        <div className="pt-2">
          <VoiceGuidance />
        </div>
      </details>
      {recorder.isRecording && (
        <div className="space-y-3 border border-destructive/30 bg-destructive/5 p-4">

          <div className="flex items-center justify-between">

            <span
              role="status"
              className="flex items-center gap-2 text-sm font-medium text-destructive"
            >
              <span className="size-3 animate-pulse rounded-full bg-destructive" />
              Recording
            </span>

            <span className="font-mono text-lg font-semibold">
              {formatTime(recorder.seconds)}
              {" / "}
              {formatTime(MAX_RECORDING_SECONDS)}
            </span>

          </div>

          <RecordingIndicator
              elapsedSeconds={recorder.seconds}
              maxSeconds={MAX_RECORDING_SECONDS}
            />

          <p className="text-xs text-muted-foreground">
            Speak clearly. Recording stops
            automatically after approximately two minutes.
          </p>

        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">

        {!recorder.isRecording &&
          !recorder.recording && (
            <Button
              type="button"
              disabled={disabled || busy}
              onClick={() => void startRecording()}
              className="gap-2"
            >
              {recorder.isRequesting ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  Waiting for microphone...
                </>
              ) : recorder.isStopping ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  Finishing recording...
                </>
              ) : (
                <>
                  <Mic className="size-4" />
                  Start recording
                </>
              )}
            </Button>
          )}

        {recorder.isRecording && (
          <Button
            type="button"
            variant="destructive"
            onClick={recorder.stop}
            className="gap-2"
          >
            <Square className="size-4" />
            Stop recording
          </Button>
        )}

        {recorder.recording && (
          <Button
            type="button"
            disabled={disabled || busy}
            onClick={() => void transcribeRecording()}
            className="gap-2"
          >
            {transcribing ? (
              <>
                <Loader2 className="size-4 animate-spin" />
                Transcribing...
              </>
            ) : (
              <>
                <AudioLines className="size-4" />
                {error ? "Retry transcription" : "Transcribe answer"}
              </>
            )}
          </Button>
        )}

        {(recorder.recording ||
          recorder.isRecording ||
          recorder.isRequesting ||
          recorder.isStopping ||
          transcribing) && (
          <Button
            type="button"
            variant="outline"
            onClick={discardRecording}
            className="gap-2"
          >
            <Trash2 className="size-4" />
            Discard
          </Button>
        )}

      </div>

      {recorder.recording && !transcribing && (
        <p className="text-xs text-muted-foreground">
          Recording ready. Size:{" "}
          {(recorder.recording.size / 1024).toFixed(1)}
          {" KB"}
        </p>
      )}

      {transcribing && (
        <p
          role="status"
          className="text-sm text-muted-foreground"
        >
          Faster-Whisper is converting your speech
          into text. Please wait.
        </p>
      )}

      {transcribed && (
        <div
          role="status"
          className="flex items-start gap-2 text-sm text-success"
        >
          <CheckCircle2 className="mt-0.5 size-4 shrink-0" />

          <p>
            Transcription complete. Review and edit
            your answer below before submitting.
          </p>
        </div>
      )}

      {displayError && (
        <div
          role="alert"
          className="space-y-1 border border-destructive/30 p-3 text-sm text-destructive"
        >
          <p>{displayError}</p>

          <p className="text-xs">
            You can retry recording or type your answer.
          </p>
        </div>
      )}

      <p className="text-xs text-muted-foreground">
        English speech recognition · Maximum 2 minutes
        · Maximum 10 MB · No automatic submission
      </p>

    </div>
  );
}
