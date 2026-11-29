from scoring_policy import is_unanswered


LEARNING_GUIDE = {
    "python": (
        "Practice Python fundamentals, functions, "
        "data structures and exception handling."
    ),

    "oop": (
        "Build a small application demonstrating "
        "encapsulation, inheritance, polymorphism "
        "and abstraction."
    ),

    "sql": (
        "Practice SQL joins, aggregation, "
        "subqueries and query optimization."
    ),

    "postgresql": (
        "Practice PostgreSQL transactions, indexes "
        "and database constraints."
    ),

    "fastapi": (
        "Build a FastAPI CRUD application with "
        "request validation and error handling."
    ),

    "rest apis": (
        "Build a REST API using appropriate HTTP "
        "methods, status codes and validation."
    ),

    "react": (
        "Build a React application using components, "
        "hooks, state management and API integration."
    ),

    "typescript": (
        "Practice interfaces, union types, "
        "generics and type-safe API responses."
    ),

    "git": (
        "Practice Git branching, merging "
        "and conflict resolution."
    ),

    "teamwork": (
        "Prepare a teamwork example using the "
        "Situation, Task, Action and Result framework."
    ),

    "communication": (
        "Practice explaining a concept using "
        "a clear explanation and a relevant example."
    ),

    "motivation": (
        "Review the job responsibilities and prepare "
        "specific reasons for your interest in the role."
    ),

    "career goals": (
        "Prepare realistic career goals and explain "
        "how the role supports your development."
    ),
}


ALIASES = {
    "python programming": "python",
    "object-oriented programming": "oop",
    "object oriented programming": "oop",
    "rest api": "rest apis",
    "react.js": "react",
    "git and github": "git",
    "communication skills": "communication",
}


def learning_action(topic):
    key = topic.strip().casefold()
    key = ALIASES.get(key, key)

    return LEARNING_GUIDE.get(
        key,
        f"Review {topic} and practice answering "
        "role-relevant questions with concrete examples."
    )


def recommend(topic, score, answer):
    if not 0 <= score <= 100:
        raise ValueError("Invalid assessment score")

    if is_unanswered(answer):
        return (
            f"{topic}: No substantive answer was provided. "
            + learning_action(topic)
        )

    if score <= 40:
        return (
            f"{topic}: Prioritize revision. "
            + learning_action(topic)
        )

    if score <= 60:
        return (
            f"{topic}: Strengthen your understanding. "
            + learning_action(topic)
        )

    if score <= 80:
        return (
            f"{topic}: Refine your explanation with "
            "more precise reasoning and practical examples."
        )

    return None


def build_recommendations(assessments, limit=5):
    ordered = sorted(
        assessments,
        key=lambda item: item["score"]
    )

    recommendations = []
    seen = set()

    for item in ordered:
        topic = item["topic"].strip()
        key = topic.casefold()
        key = ALIASES.get(key, key)

        if not topic or key in seen:
            continue

        feedback = recommend(
            topic,
            item["score"],
            item["answer"]
        )

        if feedback:
            recommendations.append(feedback)
            seen.add(key)

        if len(recommendations) >= limit:
            break

    return recommendations
