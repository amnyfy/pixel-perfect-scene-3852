import { useEffect, useState } from "react";
import { interviewService } from "@/services/mock-store";
import type { Interview } from "@/types/interview-ai";

export function useInterviews() {
  const [interviews, setInterviews] = useState<Interview[]>([]);
  useEffect(() => {
    const refresh = () => setInterviews(interviewService.list());
    refresh();
    window.addEventListener("interviewai:update", refresh);
    window.addEventListener("storage", refresh);
    return () => {
      window.removeEventListener("interviewai:update", refresh);
      window.removeEventListener("storage", refresh);
    };
  }, []);
  return interviews;
}