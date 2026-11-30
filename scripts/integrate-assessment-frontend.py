from pathlib import Path

root = Path.cwd()
changes = {}


def replace(path, old, new):
    file = root / path

    source = changes.get(file)

    if source is None:
        source = file.read_text()

    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            f"{path}: expected one anchor, found {count}: "
            f"{old[:100]}"
        )

    changes[file] = source.replace(old, new, 1)


def prepend(path, text):
    file = root / path

    source = changes.get(file)

    if source is None:
        source = file.read_text()

    if text in source:
        raise RuntimeError(
            f"Import already present: {path}"
        )

    changes[file] = text + "\n" + source


# 1. Shared API contract

local_ai = "src/services/local-ai.ts"

prepend(
    local_ai,
    'import type { AssessmentDetails } from "@/types/assessment";'
)

replace(
    local_ai,
    "export interface InterviewReport {\n  score: number;",
    """export interface InterviewReport {
  score: number | null;
  assessment_details?: AssessmentDetails | null;"""
)


# 2. Report page

report = "src/routes/reports.$interviewId.tsx"

prepend(
    report,
    'import { AssessmentDetailsPanel } from "@/components/interview/assessment-details";'
)

prepend(
    report,
    'import { assessmentDisplay, isValidScore } from "@/lib/assessment-display";'
)

replace(
    report,
    "const report = session?.report;",
    """const report = session?.report;

  const display = assessmentDisplay(
    report?.score,
    report?.assessment_details
  );"""
)

replace(
    report,
    "Overall score",
    "{display.label}"
)

replace(
    report,
    "{report.score}/100",
    "{display.value}"
)

replace(
    report,
    "<AssessmentScore score={report.score} />",
    """{report.assessment_details ? (
                <AssessmentDetailsPanel
                  details={report.assessment_details}
                  questions={session.messages
                    .filter((message) =>
                      message.speaker === "interviewer"
                    )
                    .map((message) => message.text)}
                />
              ) : isValidScore(report.score) ? (
                <AssessmentScore score={report.score} />
              ) : (
                <p className="text-sm text-muted-foreground">
                  Assessment score unavailable.
                </p>
              )}"""
)

replace(
    report,
    "This assessment is saved permanently to your account.",
    "This assessment is saved to your account."
)


# 3. Interview completion page

live = "src/routes/interview.$interviewId.tsx"

prepend(
    live,
    'import { assessmentDisplay } from "@/lib/assessment-display";'
)

replace(
    live,
    'const completed = session?.status === "completed";',
    """const completed = session?.status === "completed";

  const assessment = assessmentDisplay(
    session?.report?.score,
    session?.report?.assessment_details
  );"""
)

replace(
    live,
    "AI assessment score",
    "{assessment.label}"
)

replace(
    live,
    "{session.report.score}/100",
    "{assessment.value}"
)

replace(
    live,
    "Preliminary AI feedback, not a hiring decision.",
    "{assessment.description}"
)


# 4. Dashboard analytics

dashboard = "src/routes/dashboard.tsx"

prepend(
    dashboard,
    'import { isValidScore, formatSavedScore } from "@/lib/assessment-display";'
)

replace(
    dashboard,
    """typeof interview.score === "number" &&
      Number.isFinite(interview.score)""",
    "isValidScore(interview.score)"
)

replace(
    dashboard,
    'label="Average assessment"',
    'label="Average legacy score"'
)

replace(
    dashboard,
    'detail="Across completed sessions"',
    'detail={`Based on ${scored.length} numerical reports`}'
)

replace(
    dashboard,
    'label="Latest score"',
    'label="Latest legacy score"'
)

replace(
    dashboard,
    'detail="Most recent practice"',
    'detail="Most recent numerical report"'
)

replace(
    dashboard,
    "Assessment scores across practice sessions",
    "Legacy numerical scores only; provisional ranges excluded"
)

replace(
    dashboard,
    "Complete an interview to see your performance trend.",
    "No numerical assessment scores available."
)

replace(
    dashboard,
    'name: "Graded assessments",',
    'name: "Numerical assessments",'
)

replace(
    dashboard,
    """{
          name: "Cancelled interviews",""",
    """{
          name: "Completed without exact score",
          value: completed.length - scored.length,
        },
        {
          name: "Cancelled interviews","""
)

replace(
    dashboard,
    '{interview.score == null ? "Not graded" : `${interview.score}/100`}',
    '{formatSavedScore(interview.score)}'
)

replace(
    dashboard,
    '{interview.score ?? "—"}',
    '{isValidScore(interview.score) ? interview.score : "—"}'
)


# 5. Interview history

history = "src/routes/history.tsx"

prepend(
    history,
    'import { formatSavedScore } from "@/lib/assessment-display";'
)

replace(
    history,
    'label="Average score"',
    'label="Average legacy score"'
)

replace(
    history,
    'label="Best score"',
    'label="Best legacy score"'
)

replace(
    history,
    "Saved assessment scores across completed sessions",
    "Legacy numerical scores only; provisional ranges excluded"
)

replace(
    history,
    "Complete an interview to see your assessment scores.",
    "No numerical assessment scores available."
)

replace(
    history,
    """{typeof item.score === "number"
      ? `${item.score}/100`
      : "—"}""",
    "{formatSavedScore(item.score)}"
)


# 6. My interviews

interviews = "src/routes/interviews.tsx"

prepend(
    interviews,
    'import { formatSavedScore } from "@/lib/assessment-display";'
)

replace(
    interviews,
    """{interview.score !== undefined && <span className="ml-2 font-medium text-foreground">Score {interview.score}/100</span>}""",
    """{interview.status === "completed" && <span className="ml-2 font-medium text-foreground">{formatSavedScore(interview.score)}</span>}"""
)


# Apply only after every anchor has been validated.

for file, source in changes.items():
    file.write_text(source)
    print(f"UPDATED: {file.relative_to(root)}")

print(
    f"PASS: Frontend integration applied "
    f"to {len(changes)} existing files."
)
