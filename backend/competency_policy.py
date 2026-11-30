import re
import unicodedata

from question_quality import ALIASES, SOFT_SKILLS


EXTRA_ALIASES = {
    "postgres": "postgresql",
    "postgres sql": "postgresql",
    "structured query language": "sql",
    "python3": "python",
    "python 3": "python",
    "fast api": "fastapi",
    "type script": "typescript",
    "java script": "javascript",
    "js": "javascript",
    "node.js": "nodejs",
    "node js": "nodejs",
    "nodejs": "nodejs",
    "restful api": "rest apis",
    "restful services": "rest apis",
    "version control with git": "git",
    "communication skills": "communication",
}

CANONICAL_LABELS = {
    "python": "Python",
    "postgresql": "PostgreSQL",
    "sql": "SQL",
    "fastapi": "FastAPI",
    "rest apis": "REST APIs",
    "react": "React",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "nodejs": "Node.js",
    "git": "Git",
    "oop": "OOP",
}


def canonical_skill(skill):
    value = unicodedata.normalize("NFKC", skill)
    value = re.sub(r"\s+", " ", value)
    value = value.strip().casefold()

    value = ALIASES.get(value, value)

    return EXTRA_ALIASES.get(value, value)


def normalize_skills(skills, limit=12):
    result = []
    seen = set()

    for skill in skills:
        if not isinstance(skill, str):
            continue

        label = " ".join(skill.split())
        key = canonical_skill(label)

        if not key or key in seen:
            continue

        if len(label) > 120:
            continue

        if "[" in label or "]" in label:
            continue

        seen.add(key)

        result.append(
            CANONICAL_LABELS.get(key, label)
        )

        if len(result) >= limit:
            break

    return result


def select_technical_skills(skills):
    soft = {
        canonical_skill(skill)
        for skill in SOFT_SKILLS
    }

    return [
        skill for skill in normalize_skills(skills)
        if canonical_skill(skill) not in soft
    ]


def remaining_competencies(skills, covered):
    covered_keys = {
        canonical_skill(skill)
        for skill in covered
        if skill
    }

    return [
        skill for skill in normalize_skills(skills)
        if canonical_skill(skill) not in covered_keys
    ]


def resolve_competency(topic, skills):
    if not topic:
        return None

    key = canonical_skill(topic)

    for skill in skills:
        if canonical_skill(skill) == key:
            return skill

    return None


def mentions_competency(question, topic):
    key = canonical_skill(topic)

    variants = {key, topic.casefold()}

    for alias, target in {
        **ALIASES,
        **EXTRA_ALIASES,
    }.items():
        if canonical_skill(target) == key:
            variants.add(alias)

    normalized = unicodedata.normalize(
        "NFKC", question
    ).casefold()

    return any(
        re.search(
            r"(?<!\w)" + re.escape(variant) + r"(?!\w)",
            normalized,
        )
        for variant in variants
        if variant
    )
