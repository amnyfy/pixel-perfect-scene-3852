import type { User } from "@/types/interview-ai";

const API_URL = (
  import.meta.env["VITE_API_BASE_URL"] ??
  "http://127.0.0.1:8000/api"
).replace(/\/+$/, "");

const TOKEN_KEY = "interviewai_access_token";

interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(TOKEN_KEY);
}

function saveToken(token: string): void {
  window.sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearAccessToken(): void {
  if (typeof window !== "undefined") {
    window.sessionStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");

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

    throw new Error(
      `Authentication request failed (${response.status}).`
    );
  }

  return data as T;
}

export const authService = {
  async register(
    name: string,
    email: string,
    password: string
  ): Promise<User> {
    const data = await request<AuthResponse>(
      "/auth/register",
      {
        method: "POST",
        body: JSON.stringify({ name, email, password }),
      }
    );

    saveToken(data.access_token);
    return data.user;
  },

  async login(
    email: string,
    password: string
  ): Promise<User> {
    const data = await request<AuthResponse>(
      "/auth/login",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    );

    saveToken(data.access_token);
    return data.user;
  },

  async getCurrentUser(): Promise<User | null> {
    const token = getAccessToken();

    if (!token) return null;

    try {
      return await request<User>("/auth/me", {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
    } catch {
      clearAccessToken();
      return null;
    }
  },

  logout(): void {
    clearAccessToken();
  },
};
