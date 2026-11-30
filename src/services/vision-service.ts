import { authenticatedRequest } from "@/services/authenticated-api";

export type FaceStatus =
  | "no_face"
  | "single_face"
  | "multiple_faces";

export interface FaceDetectionResult {
  face_count: number;
  status: FaceStatus;
  face_present: boolean;
  single_face: boolean;
}

export const visionService = {
  async detect(
    interviewId: string,
    frame: Blob,
    signal: AbortSignal
  ): Promise<FaceDetectionResult> {
    const form = new FormData();

    form.append("file", frame, "frame.jpg");

    return authenticatedRequest<FaceDetectionResult>(
      `/interviews/${encodeURIComponent(interviewId)}/vision/detect`,
      {
        method: "POST",
        body: form,
        signal,
      }
    );
  },
};
