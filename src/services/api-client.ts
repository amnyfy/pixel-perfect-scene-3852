import type { APIResponse } from "@/types/interview-ai";

export const API_BASE_URL = import.meta.env["VITE_API_BASE_URL"] ?? "http://localhost:8000/api";

/** Shared HTTP boundary for the future FastAPI connection; demo services stay local for now. */
export async function apiRequest<T>(path: string, init?: RequestInit): Promise<APIResponse<T>> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) throw new Error(`Request failed with status ${response.status}`);
  return (await response.json()) as APIResponse<T>;
}