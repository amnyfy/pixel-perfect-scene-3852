from pathlib import Path

root = Path.cwd()

files = [
    "audio_service/main.py",
    "audio_service/tts.py",
    "audio_service/tts_routes.py",
    "audio_service/requirements.txt",
    "backend/audio.py",
    "backend/test_audio.py",
    "backend/test_tts.py",
    "src/services/audio-service.ts",
    "src/hooks/use-audio-recorder.ts",
    "src/components/interview/question-player.tsx",
    "src/components/interview/voice-recorder.tsx",
    "src/components/interview/recording-indicator.tsx",
    "src/components/interview/voice-guidance.tsx",
    "src/hooks/use-interview-recovery.ts",
    "src/routes/interview.$interviewId.tsx",
]

print("===== AUDIO SOURCE INVENTORY =====")

for name in files:
    path = root / name

    if path.is_file():
        print(
            "FOUND:",
            name,
            f"({path.stat().st_size} bytes)"
        )
    else:
        print("NOT FOUND:", name)

for name in files:
    path = root / name

    if not path.is_file():
        continue

    print("\n" + "=" * 70)
    print("SOURCE:", name)
    print("=" * 70)

    for number, line in enumerate(
        path.read_text(
            errors="replace"
        ).splitlines(), 1
    ):
        print(f"{number:04d}: {line}")

print("\n===== AUDIO TEST INVENTORY =====")

for path in sorted(
    (root / "backend").glob("test_*.py")
):
    if any(
        term in path.name
        for term in ("audio", "voice", "tts", "speech")
    ):
        print(path.relative_to(root))

print("\n===== AUDIO AUDIT FINISHED =====")
