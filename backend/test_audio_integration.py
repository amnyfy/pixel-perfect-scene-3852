import httpx
import getpass

from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import uuid4

BASE = "http://127.0.0.1:8000/api"

AUDIO = (
    Path.home()
    / "Desktop/interview-ai-audio/real-answer.wav"
)

assert AUDIO.is_file(), "Recording not found"

email = input("Registered email: ").strip()
password = getpass.getpass("Password: ")

passed = 0


def check(name, condition):
    global passed

    if not condition:
        raise SystemExit(f"FAIL: {name}")

    passed += 1
    print(f"PASS {passed}: {name}")


with httpx.Client(timeout=360.0) as client:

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

    created = client.post(
        f"{BASE}/interviews",
        headers=headers,
        json={
            "role": "Python Developer - Audio Test",
            "type": "Technical",
            "difficulty": "Intermediate",
            "duration": 30,
            "scheduledAt": (
                datetime.now(timezone.utc)
                + timedelta(days=1)
            ).isoformat(),
            "topics": "Python, OOP",
            "resumeName": ""
        }
    )

    if created.status_code != 201:
        print(created.text)

    check(
        "Test interview created",
        created.status_code == 201
    )

    interview_id = created.json()["id"]
    url = f"{BASE}/interviews/{interview_id}"

    print("Test interview ID:", interview_id)

    def transcribe(question_id, auth=None, path=url):
        with AUDIO.open("rb") as recording:
            return client.post(
                f"{path}/transcribe",
                headers=auth,
                data={"question_id": question_id},
                files={
                    "file": (
                        "answer.wav",
                        recording,
                        "audio/wav"
                    )
                }
            )

    response = transcribe("test")

    check(
        "Unauthenticated access rejected",
        response.status_code == 401
    )

    response = transcribe(
        "test", headers,
        f"{BASE}/interviews/{uuid4()}"
    )

    check(
        "Unknown interview rejected",
        response.status_code == 404
    )

    response = transcribe("test", headers)

    check(
        "Unstarted interview rejected",
        response.status_code == 409
    )

    print("\nPreparing job description...")

    prepared = client.put(
        f"{url}/prepare",
        headers=headers,
        json={
            "jd": (
                "We are hiring a Junior Python Developer "
                "with knowledge of Python programming, "
                "object-oriented programming, REST APIs, "
                "SQL databases and Git version control."
            )
        }
    )

    check(
        "Job description prepared",
        prepared.status_code == 200
    )

    print("\nStarting interview...")

    started = client.post(
        f"{url}/start",
        headers=headers
    )

    check(
        "Interview started",
        started.status_code == 200
    )

    session = started.json()
    question = session["messages"][-1]
    question_id = question["id"]

    print("AI Question:", question["text"])

    response = transcribe(
        str(uuid4()), headers
    )

    check(
        "Invalid question ID rejected",
        response.status_code == 409
    )

    print("\nTranscribing recorded answer...")

    response = transcribe(question_id, headers)

    if response.status_code != 200:
        print(response.text)

    check(
        "Authenticated transcription successful",
        response.status_code == 200
    )

    result = response.json()

    check(
        "Transcript is not empty",
        bool(result["transcript"].strip())
    )

    print("\n===== TRANSCRIPTION =====")
    print("Transcript:", result["transcript"])
    print("Language:", result["language"])
    print("Duration:", result["duration"])
    print("Processing time:", result["processing_time"])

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
        "Transcription did not submit answer",
        after["questionsAnswered"]
        == session["questionsAnswered"]
    )

    check(
        "Interview messages unchanged",
        after["messages"] == session["messages"]
    )

    response = client.post(
        f"{url}/transcribe",
        headers=headers,
        data={"question_id": question_id},
        files={
            "file": (
                "invalid.txt",
                b"not an audio file",
                "text/plain"
            )
        }
    )

    check(
        "Unsupported file format rejected",
        response.status_code == 415
    )

    response = client.post(
        f"{url}/transcribe",
        headers=headers,
        data={"question_id": question_id},
        files={
            "file": (
                "invalid.wav",
                b"not valid audio",
                "audio/wav"
            )
        }
    )

    check(
        "Corrupted audio rejected",
        response.status_code == 422
    )

    print(f"\nALL {passed} CHECKS PASSED")
