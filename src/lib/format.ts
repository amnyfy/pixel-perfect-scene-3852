import type { InterviewStatus } from "@/types/interview-ai";

export function formatDateTime(value: string) {
  return new Intl.DateTimeFormat("en", { weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(value));
}

export function formatDate(value: string) {
  return new Intl.DateTimeFormat("en", { month: "short", day: "numeric", year: "numeric" }).format(new Date(value));
}

export function statusLabel(status: InterviewStatus) {
  return { scheduled: "Scheduled", completed: "Completed", cancelled: "Cancelled", missed: "Missed" }[status];
}

export function statusTone(status: InterviewStatus) {
  return {
    scheduled: "border-info/20 bg-info/10 text-info-foreground",
    completed: "border-success/20 bg-success/10 text-success",
    cancelled: "border-border bg-muted text-muted-foreground",
    missed: "border-warning/30 bg-warning/15 text-warning-foreground",
  }[status];
}