import io
import wave
import time
import httpx
import getpass

from pathlib import Path
from uuid import uuid4

BASE = "http://127.0.0.1:8000/api"

INTERVIEW_ID = "2c85640a-70b8-46ce-bb86-0275bf353d6f"

OUTPUT = Path("/tmp/interviewai-authenticated-question.wav")

email = input("Registered email: ").strip()
password = getpass.getpass("Password: ")

passed = 0


def check(name, condition):
    global passed

    if not condition:
        raise SystemExit(f"FAIL: {name}")

    passed += 1
    print(f"PASS {passed}: {name}")


with httpx.Client(timeout=120.0) as client:

    login = client.post(
        f"{BASE}/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    check("Login successful", login.status_code == 200)

    headers = {
        "Authorization":
            f"Bearer {login.json()['access_token']}"
    }

    url = f"{BASE}/interviews/{INTERVIEW_ID}"

    session = client.get(
        f"{url}/session",
        headers=headers
    )

    check(
        "Existing interview retrieved",
        session.status_code == 200
    )

    before = session.json()

    check(
        "Interview already started",
        bool(before["startedAt"])
    )

    check(
        "Active question available",
        bool(before["messages"])
        and before["messages"][-1]["speaker"]
        == "interviewer"
    )

    question = before["messages"][-1]
    question_id = question["id"]

    print("\nAI Question:", question["text"])

    audio_url = (
        f"{url}/questions/{question_id}/audio"
    )

    response = client.get(audio_url)

    check(
        "Unauthenticated access rejected",
        response.status_code == 401
    )

    response = client.get(
        f"{url}/questions/{uuid4()}/audio",
        headers=headers
    )

    check(
        "Invalid question rejected",
        response.status_code == 409
    )

    response = client.get(
        f"{BASE}/interviews/{uuid4()}"
        f"/questions/{question_id}/audio",
        headers=headers
    )

    check(
        "Unknown interview rejected",
        response.status_code == 404
    )

    print("\nGenerating question audio...")

    start = time.perf_counter()

    response = client.get(
        audio_url,
        headers=headers
    )

    elapsed = time.perf_counter() - start

    if response.status_code != 200:
        print(response.text)

    check(
        "Authenticated speech generation successful",
        response.status_code == 200
    )

    check(
        "Correct audio content type",
        response.headers.get(
            "content-type", ""
        ).startswith("audio/wav")
    )

    with wave.open(
        io.BytesIO(response.content), "rb"
    ) as audio:

        duration = (
            audio.getnframes()
            / audio.getframerate()
        )

        sample_rate = audio.getframerate()

    check("Valid WAV audio generated", duration > 0)

    OUTPUT.write_bytes(response.content)

    print("\n===== AUDIO RESULT =====")
    print("Duration:", round(duration, 2), "seconds")
    print("Sample rate:", sample_rate, "Hz")
    print("Request time:", round(elapsed, 2), "seconds")
    print("Audio size:", len(response.content), "bytes")
    print("Saved to:", OUTPUT)

    replay = client.get(
        audio_url,
        headers=headers
    )

    check(
        "Question replay successful",
        replay.status_code == 200
        and replay.headers.get(
            "content-type", ""
        ).startswith("audio/wav")
        and len(replay.content) > 44
    )

    restored = client.get(
        f"{url}/session",
        headers=headers
    )

    check(
        "Session remains accessible",
        restored.status_code == 200
    )

    after = restored.json()

    check(
        "Interview progress unchanged",
        before["questionsAnswered"]
        == after["questionsAnswered"]
    )

    check(
        "Saved interview messages unchanged",
        before["messages"] == after["messages"]
    )

    check(
        "Interview status unchanged",
        before["status"] == after["status"]
    )

    print(f"\nALL {passed} CHECKS PASSED")
