from pathlib import Path
import ast

ROOT = Path(__file__).resolve().parents[1]

changes = {}


def load(relative):

    return (ROOT / relative).read_text()


def replace_once(source, old, new):

    count = source.count(old)

    if count != 1:
        raise RuntimeError(
            f"Expected one matching anchor, found {count}: "
            f"{old[:100]}"
        )

    return source.replace(old, new, 1)


# 1. SQLAlchemy model

relative = "backend/interview_models.py"
source = load(relative)

source = replace_once(
    source,
    "    score: Mapped[int] = mapped_column(Integer)",
    """    score: Mapped[int | None] = mapped_column(Integer)

    assessment_details: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True
    )""",
)

changes[relative] = source


# 2. Saved report schema

relative = "backend/session_schemas.py"
source = load(relative)

source = replace_once(
    source,
    "    score: int = Field(ge=0, le=100)",
    """    score: int | None = Field(ge=0, le=100)
    assessment_details: dict | None = None""",
)

changes[relative] = source


# 3. Session persistence and report retrieval

relative = "backend/interview_sessions.py"
source = load(relative)

old = "not_assessed=report.not_assessed"

if source.count(old) != 2:
    raise RuntimeError(
        "Unexpected report serialization structure"
    )

source = source.replace(
    old,
    """not_assessed=report.not_assessed,
            assessment_details=report.assessment_details""",
)

source = replace_once(
    source,
    "not_assessed=result.not_assessed",
    """not_assessed=result.not_assessed,
        assessment_details=result.assessment_details""",
)

changes[relative] = source


# 4. Main report response schema

relative = "backend/main.py"
source = load(relative)

source = replace_once(
    source,
    "    score: int = Field(ge=0,le=100)",
    """    score: int | None = Field(ge=0,le=100)
    assessment_details: dict | None = None""",
)


# 5. Replace only the report function body.
# Preserve the authenticated endpoint decorator.

tree = ast.parse(source)

nodes = [
    node for node in tree.body
    if isinstance(node, ast.AsyncFunctionDef)
    and node.name == "report"
]

if len(nodes) != 1:
    raise RuntimeError(
        "Expected exactly one report function"
    )

node = nodes[0]

old_function = ast.get_source_segment(
    source, node
)

if "constrained_score" not in old_function:
    raise RuntimeError(
        "Unexpected existing assessment engine"
    )

new_function = '''async def report(session: Session):

    from persistent_assessment import (
        build_persistent_assessment,
    )

    if not session.history:
        raise HTTPException(
            422,
            "At least one answered question is required."
        )

    plan = await get_interview_plan(session.jd)

    covered = set()

    for turn in session.history:

        topic = get_topic(turn.question)

        if topic:
            resolved = resolve_competency(
                topic, plan.skills
            )

            covered.add(
                (resolved or topic).casefold()
            )

    result = await build_persistent_assessment(
        session.history,
        session.interview_type,
    )

    not_assessed = [
        skill for skill in plan.skills
        if skill.casefold() not in covered
    ]

    return Report(
        score=result["score"],
        strengths=result["strengths"],
        improvements=result["improvements"],
        not_assessed=not_assessed,
        assessment_details=result["assessment_details"],
    )'''

source = replace_once(
    source,
    old_function,
    new_function,
)

changes[relative] = source


# Validate every proposed change before writing.

for relative, source in changes.items():

    compile(source, relative, "exec")

    print("PASS: Validated", relative)


# Apply only after all validations succeed.

for relative, source in changes.items():

    (ROOT / relative).write_text(source)

    print("UPDATED:", relative)


print("PASS: Backend assessment integration applied")
