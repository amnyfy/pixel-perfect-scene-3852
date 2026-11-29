import {
  AlertCircle,
  Loader2,
  RefreshCw,
} from "lucide-react";

import { Button } from "@/components/ui/button";

interface Props {
  loading: boolean;
  error: string | null;
  hasLoaded: boolean;
  retry: () => void;
}

export function InterviewDataState({
  loading,
  error,
  hasLoaded,
  retry,
}: Props) {
  if (loading) {
    return (
      <div
        role="status"
        className="mb-5 flex items-center gap-3 border border-border bg-card p-4"
      >
        <Loader2 className="size-5 animate-spin text-primary" />
        <p className="text-sm text-muted-foreground">
          {hasLoaded
            ? "Refreshing interview records..."
            : "Loading your interview records..."}
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div
        role="alert"
        className="mb-5 flex flex-wrap items-center gap-3 border border-destructive/25 bg-destructive/5 p-4"
      >
        <AlertCircle className="size-5 shrink-0 text-destructive" />

        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">
            Unable to load interviews
          </p>

          <p className="mt-1 text-xs text-muted-foreground">
            {error}
          </p>

          {hasLoaded && (
            <p className="mt-1 text-xs text-muted-foreground">
              Showing previously loaded records.
              They may not be up to date.
            </p>
          )}
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={retry}
          className="gap-2"
        >
          <RefreshCw className="size-3.5" />
          Retry
        </Button>
      </div>
    );
  }

  return null;
}
