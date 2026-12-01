from pathlib import Path
import re

root = Path("src")
files = sorted(root.rglob("*.tsx"))

patterns = {
    "Clickable non-button elements": (
        r"<(?:div|span)\b[^>]*\bonClick\s*="
    ),
    "Positive tabindex": (
        r"tabIndex\s*=\s*(?:\{[1-9]\d*\}|\"[1-9]\d*\")"
    ),
    "Autofocus usage": r"\bautoFocus\b",
    "Removed focus outline": r"outline-none",
    "Fixed viewport height": r"\bh-screen\b",
    "Overflow restrictions": r"overflow-hidden",
    "Small text": r"text-\[(?:8|9|10)px\]",
    "Icon-only button candidates": (
        r"<Button\b[^>]*size=\"icon\""
    ),
    "Image elements requiring review": r"<img\b",
    "Animation usage": r"\banimate-[\w-]+",
}

print("===== FRONTEND ACCESSIBILITY AUDIT =====")
print(f"TSX files screened: {len(files)}")

for label, pattern in patterns.items():
    print(f"\n===== {label.upper()} =====")

    count = 0

    for path in files:
        if "components/ui" in path.as_posix():
            continue

        source = path.read_text()

        for match in re.finditer(pattern, source):
            line = source.count("\n", 0, match.start()) + 1
            print(f"REVIEW: {path}:{line}")
            count += 1

    print(f"Candidates: {count}")

print("\n===== GLOBAL CSS REVIEW =====")

css = Path("src/styles.css").read_text()

checks = {
    "Reduced motion support": "prefers-reduced-motion",
    "Keyboard focus styling": ":focus-visible",
    "Responsive breakpoints": "@media",
    "Print stylesheet": "@media print",
    "Dynamic viewport support": "dvh",
    "Overflow wrapping": "overflow-wrap",
}

for label, marker in checks.items():
    present = marker in css
    print(f"{'PRESENT' if present else 'REVIEW'}: {label}")

print("\n===== AUDIT COMPLETE =====")
print("Review candidates are not confirmed accessibility defects.")
