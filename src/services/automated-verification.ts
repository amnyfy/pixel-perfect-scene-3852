import {
  authenticatedRequest,
} from "@/services/authenticated-api";

export interface ChallengeState {
  challenge_id: string;
  passed: boolean;
  step: number;
  total_steps: number;
  instruction:
    | "forward"
    | "image_left"
    | "image_right"
    | null;
}

export const automatedVerification = {
  start(interviewId: string) {
    return authenticatedRequest<ChallengeState>(
      `/interviews/${encodeURIComponent(interviewId)}/verification/challenge`,
      { method: "POST" }
    );
  },

  sample(
    interviewId: string,
    challengeId: string,
    frame: Blob,
    signal: AbortSignal
  ) {
    const form = new FormData();

    form.append("challenge_id", challengeId);
    form.append("file", frame, "frame.jpg");

    return authenticatedRequest<ChallengeState>(
      `/interviews/${encodeURIComponent(interviewId)}/verification/sample`,
      {
        method: "POST",
        body: form,
        signal,
      }
    );
  },
};
