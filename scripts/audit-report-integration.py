from pathlib import Path
import ast
import re

ROOT = Path(__file__).resolve().parents[1]


def heading(title):

    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def show_file(relative):

    path = ROOT / relative

    heading(relative)

    if not path.exists():
        print("FILE NOT FOUND")
        return

    for number, line in enumerate(
        path.read_text().splitlines(), 1
    ):
        print(f"{number:04d}: {line}")


def show_python_nodes(relative, names):

    path = ROOT / relative

    heading(relative)

    if not path.exists():
        print("FILE NOT FOUND")
        return

    source = path.read_text()
    lines = source.splitlines()

    tree = ast.parse(source)

    for node in tree.body:

        if isinstance(
            node,
            (ast.Import, ast.ImportFrom)
        ):

            print(ast.get_source_segment(
                source, node
            ))

        elif getattr(node, "name", None) in names:

            print()

            start = min(
                [node.lineno]
                + [
                    item.lineno
                    for item in getattr(
                        node, "decorator_list", []
                    )
                ]
            )

            for number in range(
                start, node.end_lineno + 1
            ):

                print(
                    f"{number:04d}: "
                    f"{lines[number - 1]}"
                )


show_python_nodes(
    "backend/main.py",
    {
        "Report",
        "Session",
        "Turn",
        "report",
        "health",
    },
)


for relative in [
    "backend/assessment_v2.py",
    "backend/assessment_classifier.py",
    "backend/session_schemas.py",
    "backend/interview_models.py",
    "backend/interview_sessions.py",
    "backend/interviews.py",
    "src/services/session-service.ts",
    "src/services/interview-service.ts",
    "src/services/local-ai.ts",
    "src/routes/reports.$interviewId.tsx",
    "src/routes/dashboard.tsx",
    "src/routes/history.tsx",
    "src/routes/interviews.tsx",
]:

    show_file(relative)


heading("FRONTEND SCORE REFERENCES")

pattern = re.compile(
    r"\bscore\b|averageScore|"
    r"not_assessed|questionsAnswered|"
    r"AssessmentScore|AssessmentSummary"
)

for path in sorted(
    (ROOT / "src").rglob("*")
):

    if path.suffix not in {".ts", ".tsx"}:
        continue

    matches = []

    for number, line in enumerate(
        path.read_text().splitlines(), 1
    ):

        if pattern.search(line):
            matches.append((number, line))

    if matches:

        print("\nFILE:", path.relative_to(ROOT))

        for number, line in matches:
            print(f"{number:04d}: {line}")


heading("ASSESSMENT UI COMPONENTS")

for path in sorted(
    (ROOT / "src" / "components").rglob("*.tsx")
):

    if "assessment" in path.name.lower():

        show_file(
            str(path.relative_to(ROOT))
        )


heading("MIGRATION INVENTORY")

directory = ROOT / "backend" / "migrations"

if directory.exists():

    for path in sorted(directory.iterdir()):

        if path.is_file():
            print(path.name)


heading("AUDIT FINISHED")
