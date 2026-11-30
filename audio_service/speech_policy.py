import re
import unicodedata


PRONUNCIATIONS = {
    "HTTPS": "H T T P S",
    "HTTP": "H T T P",
    "REST": "rest",
    "APIs": "A P I's",
    "API": "A P I",
    "SQL": "S Q L",
    "PostgreSQL": "Postgres Q L",
    "JSON": "Jason",
    "HTML": "H T M L",
    "CSS": "C S S",
    "JWT": "J W T",
    "OOP": "O O P",
    "DBMS": "D B M S",
    "CPU": "C P U",
    "GPU": "G P U",
    "URL": "U R L",
    "URLs": "U R L's",
    "UI": "U I",
    "UX": "U X",
    "TCP": "T C P",
    "UDP": "U D P",
    "DNS": "D N S",
    "SSH": "S S H",
    "CRUD": "crud",
    "CI/CD": "C I, C D",
    "Node.js": "Node J S",
    "React.js": "React J S",
    "C++": "C plus plus",
    "C#": "C sharp",
}

PATTERN = re.compile(
    r"(?<![\w])(?:"
    + "|".join(
        re.escape(term)
        for term in sorted(
            PRONUNCIATIONS,
            key=len,
            reverse=True,
        )
    )
    + r")(?![\w])"
)


def prepare_spoken_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)

    text = re.sub(
        r"^\s*\[[^\]\n]{1,100}\]\s*",
        "",
        text,
        count=1,
    )

    text = text.replace("**", "")
    text = text.replace("`", "")

    text = PATTERN.sub(
        lambda match: PRONUNCIATIONS[match.group()],
        text,
    )

    return re.sub(r"\s+", " ", text).strip()
