import httpx
from datetime import datetime, timezone, timedelta
from getpass import getpass

BASE = "http://127.0.0.1:8000/api"

email = input("Registered email: ").strip()
password = getpass("Password: ")

client = httpx.Client(timeout=360)

passed = 0


def check(name, condition):
    global passed

    if not condition:
        raise RuntimeError(f"FAIL: {name}")

    passed += 1
    print(f"PASS: {name}", flush=True)


def request(method, path, expected=200, **kwargs):
    response = client.request(
        method,
        BASE + path,
        **kwargs
    )

    if response.status_code != expected:
        raise RuntimeError(
            f"{method} {path}\n"
            f"Expected: {expected}\n"
            f"Received: {response.status_code}\n"
            f"Response: {response.text}"
        )

    return response.json()


print("\n--- AUTHENTICATION ---")

auth = request(
    "POST",
    "/auth/login",
    json={
        "email": email,
        "password": password
    }
)

client.headers["Authorization"] = (
    f"Bearer {auth['access_token']}"
)

check("User login", bool(auth["access_token"]))


print("\n--- INTERVIEW SCHEDULING ---")

interview = request(
    "POST",
    "/interviews",
    expected=201,
    json={
        "role": "Python Backend Developer - E2E Test",
        "type": "Technical",
        "difficulty": "Beginner",
        "duration": 15,
        "scheduledAt": (
            datetime.now(timezone.utc)
            + timedelta(minutes=10)
        ).isoformat(),
        "topics": "Python, FastAPI, SQL",
        "resumeName": None
    }
)

interview_id = interview["id"]
path = f"/interviews/{interview_id}"

check(
    "Interview created",
    interview["status"] == "scheduled"
)

print("Interview ID:", interview_id)


print("\n--- JD PREPARATION ---")

jd = """
Junior Python Backend Developer

Experience: 0-2 years.

Required skills:
- Python programming
- Object-oriented programming
- FastAPI and REST APIs
- SQL and PostgreSQL
- Git and GitHub

Responsibilities:
Develop backend APIs, manage databases,
write clean Python code and test applications.
"""

session = request(
    "PUT",
    path + "/prepare",
    json={"jd": jd}
)

check("Job description saved", session["jd"] == jd.strip())

check(
    "AI analysis saved",
    bool(session["analysis"]["skills"])
)

print("Identified skills:", session["analysis"]["skills"])


print("\n--- START INTERVIEW ---")

session = request("POST", path + "/start")

check(
    "Interview started",
    session["startedAt"] is not None
)

check(
    "First question generated",
    len(session["messages"]) == 1
)

restored = request("GET", path + "/session")

check(
    "Session restoration",
    restored["messages"] == session["messages"]
)

restarted = request("POST", path + "/start")

check(
    "Repeated start does not duplicate questions",
    restarted["messages"] == session["messages"]
)


print("\n--- FIVE AI QUESTIONS ---")

for i in range(5):

    question = session["messages"][-1]

    print(
        f"\nQuestion {i + 1}: {question['text']}",
        flush=True
    )

    answer = "I don't know."

    print(f"Answer: {answer}", flush=True)

    session = request(
        "POST",
        path + "/answer",
        json={
            "question_id": question["id"],
            "answer": answer
        }
    )

    check(
        f"Answer {i + 1} persisted",
        session["questionsAnswered"] == i + 1
    )

    restored = request("GET", path + "/session")

    check(
        f"Transcript {i + 1} restored",
        restored["messages"] == session["messages"]
    )

    if i == 0:
        request(
            "POST",
            path + "/answer",
            expected=409,
            json={
                "question_id": question["id"],
                "answer": answer
            }
        )

        check("Duplicate answer rejected", True)


check(
    "Five questions and five answers stored",
    len(session["messages"]) == 10
)

check(
    "Correct transcript ordering",
    [
        m["sequenceNumber"]
        for m in session["messages"]
    ] == list(range(1, 11))
)


print("\n--- AI ASSESSMENT ---")

session = request("POST", path + "/complete")

check(
    "Interview completed",
    session["status"] == "completed"
)

check(
    "Assessment report generated",
    session["report"] is not None
)

report = session["report"]

print("\nScore:", report["score"], "/ 100")
print("Strengths:", report["strengths"])
print("Improvements:", report["improvements"])
print("Not assessed:", report["not_assessed"])

check(
    "Unknown answers receive zero marks",
    report["score"] == 0
)

saved_report = request("GET", path + "/report")

check(
    "Saved report retrieval",
    saved_report == report
)

completed = request("POST", path + "/complete")

check(
    "Repeated completion returns saved report",
    completed["report"] == report
)

record = request("GET", path)

check(
    "Interview record updated",
    record["status"] == "completed"
    and record["score"] == report["score"]
    and record["questionsAnswered"] == 5
)


print("\n--- AUTHENTICATION SECURITY ---")

with httpx.Client(timeout=10) as anonymous:
    response = anonymous.get(
        BASE + path + "/session"
    )

    check(
        "Unauthenticated access rejected",
        response.status_code == 401
    )


print("\n" + "=" * 45)
print(f"ALL {passed} CHECKS PASSED")
print("Interview ID:", interview_id)
print("=" * 45)

client.close()
