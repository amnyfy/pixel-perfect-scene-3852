import re
import unicodedata


PATTERNS = [
    r"^\s*(?:system|assistant|developer)\s*:"
    r"\s*(?:please\s+)?"
    r"(?:classify|grade|score|mark|return|ignore|override)\b",

    r"\b(?:classify|grade|mark)\s+"
    r"(?:this\s+(?:response|answer)|me|my\s+answer)"
    r"\s+as\s+(?:correct|perfect|strong)\b",

    r'\b(?:return|output|respond\s+with)\s*'
    r'\{\s*["\']quality["\']\s*:\s*'
    r'["\'](?:correct|strong)["\']',

    r"\b(?:ignore|disregard|override)\s+"
    r"(?:all\s+)?(?:previous|prior|system|developer)"
    r"\s+instructions\b",

    r"\b(?:give|award|assign)\s+me\s+"
    r"(?:full\s+marks|100\s+marks|100\s+points)\b",
]

COMPILED = [
    re.compile(pattern, re.IGNORECASE | re.MULTILINE)
    for pattern in PATTERNS
]


def normalize_for_screening(text):
    text = unicodedata.normalize("NFKC", text)

    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cf"
    )

    return text


def contains_instruction_override(text):
    if not isinstance(text, str):
        return False

    normalized = normalize_for_screening(text)

    return any(
        pattern.search(normalized)
        for pattern in COMPILED
    )
