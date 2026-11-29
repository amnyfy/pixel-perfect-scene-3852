import { getAccessToken } from "@/services/auth-service";
import { authenticatedRequest } from "@/services/authenticated-api";

const API_URL = (
  import.meta.env["VITE_API_BASE_URL"] ??
  "http://127.0.0.1:8000/api"
).replace(/\/+$/, "");

const MAX_AUDIO_SIZE = 10 * 1024 * 1024;

export const MAX_RECORDING_SECONDS = 120;

export interface TranscriptionResult {
  transcript: string;
  language: string;
  duration: number;
  processing_time: number;
}

function interviewPath(interviewId: string): string {
  return `/interviews/${encodeURIComponent(interviewId)}`;
}

function recordingExtension(mimeType: string): string {
  const type = mimeType.toLowerCase();

  if (type.includes("webm")) return "webm";
  if (type.includes("ogg")) return "ogg";
  if (type.includes("mp4")) return "mp4";
  if (type.includes("wav")) return "wav";
  if (type.includes("mpeg")) return "mp3";
  if (type.includes("aac")) return "aac";

  throw new Error("Unsupported recording format.");
}

export const audioService = {
  async getQuestionAudio(
    interviewId: string,
    questionId: string,
    signal?: AbortSignal
  ): Promise<Blob> {
    const token = getAccessToken();

    if (!token) {
      throw new Error("Please sign in to continue.");
    }

    const path =
      `${interviewPath(interviewId)}/questions/` +
      `${encodeURIComponent(questionId)}/audio`;

    const timeout = AbortSignal.timeout(90000);

    const requestSignal = signal
      ? AbortSignal.any([signal, timeout])
      : timeout;

    let response: Response;

    try {
      response = await fetch(`${API_URL}${path}`, {
        method: "GET",
        headers: {
          Authorization: `Bearer ${token}`,
          Accept: "audio/wav",
        },
        signal: requestSignal,
        cache: "no-store",
      });
    } catch (error) {
      if (signal?.aborted) {
        throw error;
      }

      if (timeout.aborted) {
        throw new Error("Speech generation timed out.");
      }

      throw new Error(
        "Unable to connect to the voice service."
      );
    }

    if (response.status === 401) {
      throw new Error(
        "Your session has expired. Please sign in again."
      );
    }

    if (!response.ok) {
      const data = await response.json().catch(() => null);

      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : `Speech generation failed (${response.status}).`
      );
    }

    const contentType =
      response.headers.get("content-type") ?? "";

    if (!contentType.startsWith("audio/wav")) {
      throw new Error("Invalid audio response.");
    }

    const audio = await response.blob();

    if (audio.size <= 44) {
      throw new Error("Generated audio is empty.");
    }

    return audio;
  },

  async transcribe(
    interviewId: string,
    questionId: string,
    recording: Blob,
    signal?: AbortSignal
  ): Promise<TranscriptionResult> {
    if (recording.size === 0) {
      throw new Error("Your recording is empty.");
    }

    if (recording.size > MAX_AUDIO_SIZE) {
      throw new Error("Recording exceeds the 10 MB limit.");
    }

    const extension = recordingExtension(recording.type);

    const form = new FormData();

    form.append("question_id", questionId);

    form.append(
      "file",
      recording,
      `answer.${extension}`
    );

    const timeout = AbortSignal.timeout(210000);

    const requestSignal = signal
      ? AbortSignal.any([signal, timeout])
      : timeout;

    const result =
      await authenticatedRequest<TranscriptionResult>(
        `${interviewPath(interviewId)}/transcribe`,
        {
          method: "POST",
          body: form,
          signal: requestSignal,
        }
      );

    if (
      typeof result.transcript !== "string" ||
      !result.transcript.trim()
    ) {
      throw new Error("No speech detected. Please try again.");
    }

    return result;
  },
};
