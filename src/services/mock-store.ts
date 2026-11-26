import { demoUser, getDemoInterviews, getDemoTranscript, reportDemo } from "@/mocks/mock-data";
import type { AssessmentReport, Interview, InterviewMessage, InterviewSession, User } from "@/types/interview-ai";

const keys = {
  user: "interviewai.user",
  interviews: "interviewai.interviews",
  profile: "interviewai.profile",
  sessions: "interviewai.sessions",
};

function read<T>(key: string, fallback: T): T {
  try {
    const value = window.localStorage.getItem(key);
    return value ? (JSON.parse(value) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write<T>(key: string, value: T) {
  window.localStorage.setItem(key, JSON.stringify(value));
  window.dispatchEvent(new Event("interviewai:update"));
}

export const authService = {
  getCurrentUser: () => read<User | null>(keys.user, null),
  async login(email: string, _password: string): Promise<User> {
    const account = { ...demoUser, email, name: email.split("@")[0]?.replace(/[._-]/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase()) || demoUser.name };
    write(keys.user, account);
    if (!window.localStorage.getItem(keys.interviews)) write(keys.interviews, getDemoInterviews());
    return account;
  },
  async register(name: string, email: string, _password: string): Promise<User> {
    const account = { ...demoUser, id: `candidate-${Date.now()}`, name, email };
    write(keys.user, account);
    if (!window.localStorage.getItem(keys.interviews)) write(keys.interviews, getDemoInterviews());
    return account;
  },
  logout() {
    window.localStorage.removeItem(keys.user);
    window.dispatchEvent(new Event("interviewai:update"));
  },
};

export const interviewService = {
  list(): Interview[] {
    const saved = window.localStorage.getItem(keys.interviews);
    if (saved) return read(keys.interviews, []);
    const initial = getDemoInterviews();
    write(keys.interviews, initial);
    return initial;
  },
  create(input: Omit<Interview, "id" | "status">): Interview {
    const interview: Interview = { ...input, id: `int-${Date.now()}`, status: "scheduled" };
    write(keys.interviews, [interview, ...this.list()]);
    return interview;
  },
  update(id: string, changes: Partial<Interview>) {
    const next = this.list().map((item) => item.id === id ? { ...item, ...changes } : item);
    write(keys.interviews, next);
  },
  cancel(id: string) {
    this.update(id, { status: "cancelled" });
  },
};

export const profileService = {
  get(): User {
    return read<User>(keys.profile, authService.getCurrentUser() ?? demoUser);
  },
  save(profile: User) {
    write(keys.profile, profile);
    if (authService.getCurrentUser()) write(keys.user, profile);
  },
};

export const sessionService = {
  get(interviewId: string): InterviewSession {
    const sessions = read<Record<string, InterviewSession>>(keys.sessions, {});
    return sessions[interviewId] ?? { id: `session-${interviewId}`, interviewId, messages: [] };
  },
  save(interviewId: string, messages: InterviewMessage[]) {
    const sessions = read<Record<string, InterviewSession>>(keys.sessions, {});
    sessions[interviewId] = { id: `session-${interviewId}`, interviewId, messages };
    write(keys.sessions, sessions);
  },
};

export const reportService = {
  get(interviewId: string): AssessmentReport {
    return { ...reportDemo, interviewId };
  },
  getTranscript(interviewId: string): InterviewMessage[] {
    const session = sessionService.get(interviewId);
    return session.messages.length > 0 ? session.messages : getDemoTranscript(interviewId);
  },
};