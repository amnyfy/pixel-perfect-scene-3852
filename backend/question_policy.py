from typing import Literal

Difficulty = Literal[
    "Beginner",
    "Intermediate",
    "Advanced",
]

DIFFICULTY_GUIDELINES = {
    "Beginner": (
        "Assess foundational knowledge. "
        "Use simple concepts and short examples. "
        "Do not assume professional experience. "
        "Avoid complex architecture questions."
    ),

    "Intermediate": (
        "Assess practical implementation knowledge. "
        "Use realistic coding, debugging or application scenarios. "
        "Ask the candidate to explain how or why "
        "a solution works."
    ),

    "Advanced": (
        "Assess deep understanding and technical judgment. "
        "Use challenging scenarios involving design, "
        "trade-offs, reliability, performance or limitations "
        "where relevant to the assigned skill."
    ),
}


def get_difficulty_guideline(difficulty: Difficulty):
    return DIFFICULTY_GUIDELINES[difficulty]


def get_fallback_questions(topic, difficulty):
    templates = {
        "Beginner": [
            f"Explain {topic} and describe when you would use it.",
            f"Describe a basic example of using {topic}.",
            f"What is one important concept in {topic}?",
        ],

        "Intermediate": [
            f"Describe how you would use {topic} "
            "to implement a practical solution.",

            f"How would you diagnose a common problem "
            f"when working with {topic}?",

            f"How would you verify that a solution "
            f"using {topic} works correctly?",
        ],

        "Advanced": [
            f"What limitations of {topic} would influence "
            "your choice of solution in a complex project?",

            f"How would you evaluate competing approaches "
            f"when working with {topic}?",

            f"Describe a challenging failure scenario "
            f"involving {topic} and how you would address it.",
        ],
    }

    return templates[difficulty]
