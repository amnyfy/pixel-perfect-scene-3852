import re


HR_TECHNICAL_PATTERNS = (
    r"\bdebug\b",
    r"\bhttp\s*[45]\d\d\b",
    r"\b500 error\b",
    r"\bwrite (?:a |an )?(?:sql|query|program|function)\b",
    r"\bimplement (?:a |an )?(?:api|algorithm|function)\b",
    r"\bfix(?:ing)? (?:this |the |a )?bug\b",
    r"\boptimize (?:a |the )?(?:query|database)\b",
)

BEHAVIORAL_PATTERNS = (
    r"\bdescribe a situation\b",
    r"\btell me about a time\b",
    r"\bshare a specific instance\b",
    r"\bdescribe a time\b",
    r"\bgive an example\b",
    r"\bdescribe an experience\b",
)

HR_TOPIC_PATTERNS = {
    "motivation": (
        r"\bmotivat",
        r"\binterest",
        r"\bwhy\b",
        r"\battract",
        r"\bcareer\b",
    ),
    "career goals": (
        r"\bcareer\b",
        r"\bgoal",
        r"\bfuture\b",
        r"\bdevelop",
        r"\bgrow",
    ),
    "strengths": (
        r"\bstrength",
        r"\bqualit",
        r"\bskill",
    ),
    "self-improvement": (
        r"\bimprov",
        r"\bweakness",
        r"\blearn",
        r"\bdevelop",
    ),
    "role suitability": (
        r"\brole\b",
        r"\bsuitab",
        r"\bfit\b",
        r"\bcontribut",
    ),
}


def matches_any(text, patterns):
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def valid_category(question, category, topic):
    text = question.strip()

    if not text:
        return False

    if category.casefold() == "hr":
        if matches_any(text, HR_TECHNICAL_PATTERNS):
            return False

        if matches_any(text, BEHAVIORAL_PATTERNS):
            return False

        patterns = HR_TOPIC_PATTERNS.get(
            topic.strip().casefold()
        )

        if patterns:
            return matches_any(text, patterns)

    return True
