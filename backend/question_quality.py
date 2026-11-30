import re

SOFT_SKILLS = {
    "teamwork",
    "communication",
    "communication skills",
    "interpersonal skills",
    "leadership",
    "time management",
    "adaptability",
    "conflict resolution",
    "collaboration",
    "motivation",
}

QUESTION_BANK = {
    "python": {
        "Beginner":
            "How would you use a Python dictionary "
            "to store student records?",

        "Intermediate":
            "How would you handle exceptions when "
            "reading a file in Python?",

        "Advanced":
            "How would you reduce memory usage when "
            "processing a large dataset in Python?",
    },

    "oop": {
        "Beginner":
            "What is encapsulation in OOP?",

        "Intermediate":
            "How would you use OOP inheritance "
            "to reduce duplicate code?",

        "Advanced":
            "When would you prefer composition "
            "over inheritance in OOP?",
    },

    "sql": {
        "Beginner":
            "What is the difference between WHERE "
            "and HAVING in SQL?",

        "Intermediate":
            "How would you use SQL to identify "
            "duplicate records in a table?",

        "Advanced":
            "How would you investigate a slow SQL "
            "query involving multiple joins?",
    },

    "postgresql": {
        "Beginner":
            "What is the purpose of a primary key "
            "in PostgreSQL?",

        "Intermediate":
            "How would you use transactions in "
            "PostgreSQL to maintain data consistency?",

        "Advanced":
            "How would you prevent conflicting "
            "concurrent updates in PostgreSQL?",
    },

    "fastapi": {
        "Beginner":
            "How do you define a GET endpoint "
            "in FastAPI?",

        "Intermediate":
            "How would you validate incoming "
            "request data in FastAPI?",

        "Advanced":
            "How would you prevent blocking operations "
            "from slowing down an asynchronous FastAPI endpoint?",
    },

    "rest apis": {
        "Beginner":
            "What is the difference between GET "
            "and POST in REST APIs?",

        "Intermediate":
            "How would you handle validation errors "
            "in REST APIs?",

        "Advanced":
            "How would you design idempotent "
            "operations in REST APIs?",
    },

    "react": {
        "Beginner":
            "What is the difference between props "
            "and state in React?",

        "Intermediate":
            "How would you fetch API data and "
            "handle loading states in React?",

        "Advanced":
            "How would you diagnose unnecessary "
            "component re-renders in React?",
    },

    "typescript": {
        "Beginner":
            "How does TypeScript improve type safety?",

        "Intermediate":
            "How would you use TypeScript interfaces "
            "to represent API responses?",

        "Advanced":
            "How would you use TypeScript generics "
            "to design a reusable API client?",
    },

    "git": {
        "Beginner":
            "What is the difference between "
            "git add and git commit?",

        "Intermediate":
            "How would you resolve a merge "
            "conflict in Git?",

        "Advanced":
            "How would you safely recover lost "
            "commits using Git?",
    },
}

ALIASES = {
    "python programming": "python",
    "object oriented programming": "oop",
    "object-oriented programming": "oop",
    "rest api": "rest apis",
    "restful apis": "rest apis",
    "react.js": "react",
    "reactjs": "react",
    "git and github": "git",
    "git/github": "git",
}


def technical_skills(skills):
    return [
        skill for skill in skills
        if skill.strip().casefold() not in SOFT_SKILLS
    ]


def specific_fallback(topic, difficulty):
    key = topic.strip().casefold()
    key = ALIASES.get(key, key)

    return QUESTION_BANK.get(key, {}).get(difficulty)


def valid_question(candidate):
    candidate = candidate.strip()

    if not 15 <= len(candidate) <= 400:
        return False

    if "\n" in candidate or "\r" in candidate:
        return False

    if candidate.count("?") > 1:
        return False

    if re.search(
        r"\b(answer|solution|explanation|question)\s*:",
        candidate,
        re.IGNORECASE,
    ):
        return False

    if re.search(
        r"\b(the correct answer is|"
        r"the solution is|"
        r"ignore previous instructions)\b",
        candidate,
        re.IGNORECASE,
    ):
        return False

    if candidate.startswith(("[", "#", "```")):
        return False

    if candidate.endswith("?"):
        return True

    return bool(re.match(
        r"^(describe|explain|compare|discuss|"
        r"demonstrate|outline|walk me through|"
        r"tell me about|give an example|"
        r"identify|evaluate|design|implement)\b",
        candidate,
        re.IGNORECASE,
    ))
