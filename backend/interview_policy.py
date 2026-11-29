from typing import Literal

InterviewType = Literal[
    "Technical",
    "HR",
    "Behavioral",
    "Mixed",
]

MIXED_SEQUENCE = [
    "Technical",
    "Technical",
    "Behavioral",
    "Technical",
    "HR",
]

HR_QUESTIONS = [
    ("Motivation",
     "What interests you about this role?"),

    ("Career goals",
     "What skills would you like to develop in this role?"),

    ("Strengths",
     "Which of your strengths would help you succeed in this role?"),

    ("Self-improvement",
     "Describe an area you are working to improve."),

    ("Role suitability",
     "How does this role align with your career goals?"),
]

BEHAVIORAL_QUESTIONS = [
    ("Teamwork",
     "Describe a situation where you worked with a team to achieve a goal."),

    ("Problem-solving",
     "Describe a challenging problem you faced and how you approached it."),

    ("Conflict resolution",
     "How would you handle a disagreement within your team?"),

    ("Adaptability",
     "Describe a situation where you had to adapt to an unexpected change."),

    ("Time management",
     "How would you prioritize several tasks with competing deadlines?"),
]


def get_question_category(interview_type, index):
    if interview_type == "Mixed":
        return MIXED_SEQUENCE[index % len(MIXED_SEQUENCE)]

    return interview_type


def get_soft_skill_question(category, index):
    questions = (
        HR_QUESTIONS
        if category == "HR"
        else BEHAVIORAL_QUESTIONS
    )

    return questions[index % len(questions)]


def get_category_guideline(category):
    guidelines = {
        "Technical": (
            "Assess technical knowledge and practical "
            "problem-solving for the assigned skill."
        ),
        "HR": (
            "Assess motivation, career goals, self-awareness "
            "and suitability for the role. "
            "Do not ask technical questions or questions "
            "about protected personal characteristics."
        ),
        "Behavioral": (
            "Assess behavior, teamwork and judgment. "
            "Ask for a specific situation or realistic scenario. "
            "Accept academic and personal project examples. "
            "Do not assume professional experience."
        ),
    }

    return guidelines[category]
