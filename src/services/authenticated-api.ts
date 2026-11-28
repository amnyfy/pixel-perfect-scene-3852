import { getAccessToken } from "@/services/auth-service";

const API_URL = (
  import.meta.env["VITE_API_BASE_URL"] ??
  "http://127.0.0.1:8000/api"
).replace(/\/+$/, "");

export async function authenticatedRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken();

  if (!token) {
    throw new Error("Please sign in to continue.");
  }

  const headers = new Headers(options.headers);

  headers.set("Authorization", `Bearer ${token}`);

  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;

  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      "Cannot connect to the backend. Please check that FastAPI is running."
    );
  }

  const data = await response.json().catch(() => null);

  if (response.status === 401) {
    throw new Error("Your session is invalid or expired. Please sign in again.");
  }

  if (!response.ok) {
    const detail = data?.detail;

    if (typeof detail === "string") {
      throw new Error(detail);
    }

    if (Array.isArray(detail)) {
      throw new Error(
        detail.map((item) => item.msg).join(". ")
      );
    }

    throw new Error(`Request failed (${response.status}).`);
  }

  return data as T;
}
