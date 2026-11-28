import { useEffect, useState } from "react";
import { interviewService } from "@/services/interview-service";
import { useAuth } from "@/contexts/auth-context";
import type { Interview } from "@/types/interview-ai";

export function useInterviews() {
  const { user, ready } = useAuth();
  const [interviews, setInterviews] = useState<Interview[]>([]);

  useEffect(() => {
    let active = true;
    let requestId = 0;

    setInterviews([]);

    if (!ready || !user) return;

    const refresh = async () => {
      const current = ++requestId;

      try {
        const data = await interviewService.list();

        if (active && current === requestId) {
          setInterviews(data);
        }
      } catch (error) {
        console.error("Failed to load interviews:", error);

        if (active && current === requestId) {
          setInterviews([]);
        }
      }
    };

    void refresh();

    window.addEventListener("interviewai:update", refresh);
    window.addEventListener("focus", refresh);

    return () => {
      active = false;
      window.removeEventListener("interviewai:update", refresh);
      window.removeEventListener("focus", refresh);
    };
  }, [user, ready]);

  return interviews;
}
