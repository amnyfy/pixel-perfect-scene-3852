import type { AssessmentReport, Interview, InterviewMessage, User } from "@/types/interview-ai";

const daysFromToday = (days: number, hour: number) => {
  const date = new Date();
  date.setDate(date.getDate() + days);
  date.setHours(hour, 0, 0, 0);
  return date.toISOString();
};

export const demoUser: User = {
  id: "candidate-01",
  name: "Alex Morgan",
  email: "alex.morgan@example.com",
  education: "B.S. Computer Science",
  experienceLevel: "Early career",
  preferredRoles: ["Frontend Developer", "Software Developer"],
  technicalSkills: ["React", "TypeScript", "JavaScript", "CSS", "REST APIs"],
};

export const getDemoInterviews = (): Interview[] => [
  {
    id: "int-1042",
    role: "Frontend Developer",
    type: "Technical",
    difficulty: "Intermediate",
    duration: 20,
    scheduledAt: daysFromToday(1, 14),
    status: "scheduled",
    topics: "React, accessibility, component design",
  },
  {
    id: "int-1041",
    role: "Software Developer",
    type: "Mixed",
    difficulty: "Intermediate",
    duration: 20,
    scheduledAt: daysFromToday(-2, 11),
    status: "completed",
    score: 82,
    questionsAnswered: 5,
  },
  {
    id: "int-1038",
    role: "Python Developer",
    type: "Behavioral",
    difficulty: "Beginner",
    duration: 15,
    scheduledAt: daysFromToday(-8, 15),
    status: "completed",
    score: 76,
    questionsAnswered: 4,
  },
  {
    id: "int-1032",
    role: "Data Analyst",
    type: "Technical",
    difficulty: "Advanced",
    duration: 30,
    scheduledAt: daysFromToday(-15, 10),
    status: "completed",
    score: 69,
    questionsAnswered: 6,
  },
];

export const reportDemo: AssessmentReport = {
  interviewId: "int-1041",
  overallScore: 82,
  technicalKnowledge: 84,
  correctness: 79,
  problemSolving: 86,
  communication: 78,
  relevance: 83,
  strengths: [
    "Explained trade-offs clearly when comparing implementation approaches.",
    "Connected technical decisions to user experience and maintainability.",
    "Worked through the problem in a structured, easy-to-follow way.",
  ],
  improvements: [
    "Add a concrete example when describing performance improvements.",
    "Pause briefly to outline the approach before diving into implementation details.",
  ],
  recommendations: [
    "Practice explaining one recent project in a concise, three-part story.",
    "Review browser rendering and React performance profiling techniques.",
  ],
};

export const getDemoTranscript = (interviewId: string): InterviewMessage[] => [
  {
    id: `${interviewId}-q1`,
    speaker: "interviewer",
    text: "Tell me about a feature you built that improved the experience for users. How did you decide what to change?",
    createdAt: daysFromToday(-2, 11),
  },
  {
    id: `${interviewId}-a1`,
    speaker: "candidate",
    text: "I redesigned a multi-step form after seeing where users paused. I simplified the steps, added clear progress cues, and validated each change with a small usability review.",
    createdAt: daysFromToday(-2, 11),
  },
  {
    id: `${interviewId}-q2`,
    speaker: "interviewer",
    text: "How would you make a large React list feel responsive as the amount of data grows?",
    createdAt: daysFromToday(-2, 11),
  },
  {
    id: `${interviewId}-a2`,
    speaker: "candidate",
    text: "I would measure first, then consider pagination or virtualization, keep rendering work small, and make loading states clear to the user.",
    createdAt: daysFromToday(-2, 11),
  },
];