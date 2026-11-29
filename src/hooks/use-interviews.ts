import { useCallback, useEffect, useState } from "react";
import { interviewService } from "@/services/interview-service";
import { useAuth } from "@/contexts/auth-context";
import type { Interview } from "@/types/interview-ai";

interface InterviewState {
  ownerId: string | null;
  interviews: Interview[];
  loading: boolean;
  error: string | null;
  hasLoaded: boolean;
}

export function useInterviews() {
  const { user, ready } = useAuth();
  const userId = user?.id ?? null;

  const [revision, setRevision] = useState(0);

  const [state, setState] = useState<InterviewState>({
    ownerId: null,
    interviews: [],
    loading: true,
    error: null,
    hasLoaded: false,
  });

  const retry = useCallback(() => {
    setRevision((value) => value + 1);
  }, []);

  useEffect(() => {
    let active = true;
    let requestId = 0;

    if (!ready || !userId) {
      setState({
        ownerId: null,
        interviews: [],
        loading: !ready,
        error: null,
        hasLoaded: false,
      });
      return;
    }

    const refresh = async () => {
      const current = ++requestId;

      setState((previous) => ({
        ownerId: userId,
        interviews:
          previous.ownerId === userId
            ? previous.interviews
            : [],
        hasLoaded:
          previous.ownerId === userId
            ? previous.hasLoaded
            : false,
        loading: true,
        error: null,
      }));

      try {
        const data = await interviewService.list();

        if (!active || current !== requestId) return;

        setState({
          ownerId: userId,
          interviews: data,
          loading: false,
          error: null,
          hasLoaded: true,
        });
      } catch (error) {
        if (!active || current !== requestId) return;

        setState((previous) => ({
          ...previous,
          loading: false,
          error:
            error instanceof Error
              ? error.message
              : "Unable to load interviews.",
        }));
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
  }, [userId, ready, revision]);

  const sameOwner = ready && state.ownerId === userId;

  return {
    interviews: sameOwner ? state.interviews : [],
    loading: !ready || (userId !== null && !sameOwner)
      || (sameOwner && state.loading),
    error: sameOwner ? state.error : null,
    hasLoaded: sameOwner && state.hasLoaded,
    retry,
  };
}
