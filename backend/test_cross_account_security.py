import secrets
import uuid
from datetime import datetime, timedelta, timezone

import httpx

BASE_URL = "http://127.0.0.1:8000"

passed = 0
failed = 0

client = httpx.Client(
    base_url=BASE_URL,
    timeout=360.0,
)


def check(label, response, expected):
    global passed, failed

    if response.status_code == expected:
        passed += 1
        print(f"PASS: {label} [{expected}]")
        return True

    failed += 1
    print(
        f"FAIL: {label} | "
        f"Expected {expected}, "
        f"received {response.status_code}"
    )
    return False


def register_account(label):
    email = (
        f"security-{label.lower()}-"
        f"{uuid.uuid4().hex[:10]}@example.com"
    )

    password = secrets.token_urlsafe(24) + "Aa1!"

    response = client.post(
        "/api/auth/register",
        json={
            "name": f"Security Test {label}",
            "email": email,
            "password": password,
        },
    )

    if not check(
        f"Register candidate {label}",
        response,
        201,
    ):
        raise RuntimeError("Registration failed")

    return {
        "Authorization":
            f"Bearer {response.json()['access_token']}"
    }


def create_interview(headers, label):
    response = client.post(
        "/api/interviews",
        headers=headers,
        json={
            "role": f"Security Test - {label}",
            "type": "Technical",
            "difficulty": "Intermediate",
            "duration": 30,
            "scheduledAt": (
                datetime.now(timezone.utc)
                + timedelta(days=1)
            ).isoformat(),
            "topics": "Python, SQL",
            "resumeName": "",
        },
    )

    if not check(
        f"Candidate {label} creates interview",
        response,
        201,
    ):
        raise RuntimeError("Interview creation failed")

    return response.json()["id"]


print("\n===== ACCOUNT CREATION =====\n")

a = register_account("A")
b = register_account("B")

id_a = create_interview(a, "A")
id_b = create_interview(b, "B")

path_a = f"/api/interviews/{id_a}"
path_b = f"/api/interviews/{id_b}"

print("\n===== AUTHENTICATION =====\n")

check(
    "Unauthenticated interview list rejected",
    client.get("/api/interviews"),
    401,
)

check(
    "Invalid JWT rejected",
    client.get(
        "/api/interviews",
        headers={"Authorization": "Bearer invalid-token"},
    ),
    401,
)

check(
    "Candidate A accesses own interview",
    client.get(path_a, headers=a),
    200,
)

check(
    "Candidate B accesses own interview",
    client.get(path_b, headers=b),
    200,
)

print("\n===== CROSS-ACCOUNT ACCESS =====\n")

check(
    "Candidate B cannot access A's interview",
    client.get(path_a, headers=b),
    404,
)

check(
    "Candidate A cannot access B's interview",
    client.get(path_b, headers=a),
    404,
)

check(
    "Candidate B cannot retrieve A's session",
    client.get(f"{path_a}/session", headers=b),
    404,
)

check(
    "Candidate B cannot retrieve A's report",
    client.get(f"{path_a}/report", headers=b),
    404,
)

check(
    "Candidate B cannot cancel A's interview",
    client.patch(f"{path_a}/cancel", headers=b),
    404,
)

check(
    "Candidate B cannot reschedule A's interview",
    client.patch(
        f"{path_a}/reschedule",
        headers=b,
        json={
            "scheduledAt": (
                datetime.now(timezone.utc)
                + timedelta(days=2)
            ).isoformat()
        },
    ),
    404,
)

print("\n===== INTERVIEW SESSION PROTECTION =====\n")

check(
    "Candidate B cannot modify A's JD",
    client.put(
        f"{path_a}/prepare",
        headers=b,
        json={
            "jd": "Python developer with SQL experience."
        },
    ),
    404,
)

check(
    "Candidate B cannot start A's interview",
    client.post(f"{path_a}/start", headers=b),
    404,
)

check(
    "Candidate B cannot submit A's answer",
    client.post(
        f"{path_a}/answer",
        headers=b,
        json={
            "question_id": str(uuid.uuid4()),
            "answer": "Unauthorized test answer",
        },
    ),
    404,
)

check(
    "Candidate B cannot complete A's interview",
    client.post(f"{path_a}/complete", headers=b),
    404,
)

print("\n===== AUDIO ENDPOINT PROTECTION =====\n")

check(
    "Candidate B cannot request A's question audio",
    client.get(
        f"{path_a}/questions/{uuid.uuid4()}/audio",
        headers=b,
    ),
    404,
)

check(
    "Candidate B cannot transcribe for A",
    client.post(
        f"{path_a}/transcribe",
        headers=b,
        data={"question_id": str(uuid.uuid4())},
        files={
            "file": (
                "test.wav",
                b"security-test",
                "audio/wav",
            )
        },
    ),
    404,
)


print("\n===== ADVANCED PROCTORING ISOLATION =====\n")

for label, owner_path, attacker in [
    ("B accessing A", path_a, b),
    ("A accessing B", path_b, a),
]:
    check(
        f"{label}: camera detection rejected",
        client.post(
            f"{owner_path}/vision/detect",
            headers=attacker,
            files={
                "file": (
                    "test.jpg",
                    b"synthetic-frame",
                    "image/jpeg",
                )
            },
        ),
        404,
    )

    check(
        f"{label}: presence challenge rejected",
        client.post(
            f"{owner_path}/verification/challenge",
            headers=attacker,
        ),
        404,
    )

    check(
        f"{label}: presence sample rejected",
        client.post(
            f"{owner_path}/verification/sample",
            headers=attacker,
            data={"challenge_id": "synthetic-challenge"},
            files={
                "file": (
                    "test.jpg",
                    b"synthetic-frame",
                    "image/jpeg",
                )
            },
        ),
        404,
    )

    check(
        f"{label}: heartbeat rejected",
        client.post(
            f"{owner_path}/security/heartbeat",
            headers=attacker,
            json={
                "fullscreen": True,
                "visible": True,
                "focused": True,
                "camera_ready": True,
            },
        ),
        404,
    )

    check(
        f"{label}: security event rejected",
        client.post(
            f"{owner_path}/security/events",
            headers=attacker,
            json={
                "events": [{
                    "event_id": str(uuid.uuid4()),
                    "event_type": "tab_hidden",
                }]
            },
        ),
        404,
    )

    check(
        f"{label}: security summary rejected",
        client.get(
            f"{owner_path}/security/summary",
            headers=attacker,
        ),
        404,
    )

    check(
        f"{label}: security timeline rejected",
        client.get(
            f"{owner_path}/security/timeline",
            headers=attacker,
        ),
        404,
    )

print("\n===== INTERVIEW LIST ISOLATION =====\n")

for label, headers, own_id, other_id in [
    ("A", a, id_a, id_b),
    ("B", b, id_b, id_a),
]:
    response = client.get(
        "/api/interviews",
        headers=headers,
    )

    ids = (
        {item["id"] for item in response.json()}
        if response.status_code == 200
        else set()
    )

    if ids == {own_id}:
        passed += 1
        print(f"PASS: Candidate {label} list isolated")
    else:
        failed += 1
        print(f"FAIL: Candidate {label} list isolation")

print("\n===== FINAL STATE VERIFICATION =====\n")

for label, path, headers in [
    ("A", path_a, a),
    ("B", path_b, b),
]:
    response = client.get(path, headers=headers)

    if (
        response.status_code == 200
        and response.json()["status"] == "scheduled"
        and response.json().get("startedAt") is None
        and response.json()["questionsAnswered"] == 0
    ):
        passed += 1
        print(f"PASS: Candidate {label} state preserved")
    else:
        failed += 1
        print(f"FAIL: Candidate {label} state changed")

client.close()

print("\n" + "=" * 50)
print(f"PASSED: {passed}")
print(f"FAILED: {failed}")
print(f"TOTAL:  {passed + failed}")

if failed == 0:
    print("ALL SECURITY CHECKS PASSED")
else:
    print("SECURITY ISSUES REQUIRE INVESTIGATION")

print("=" * 50)

raise SystemExit(1 if failed else 0)
