from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from request_limits import (
    RequestSizeMiddleware,
    DEFAULT_LIMIT,
    JD_UPLOAD_LIMIT,
    AUDIO_UPLOAD_LIMIT,
    get_body_limit,
)

app = FastAPI()
app.add_middleware(RequestSizeMiddleware)


@app.post("/{path:path}")
async def receive_body(request: Request):
    body = await request.body()
    return {"size": len(body)}


client = TestClient(app)
passed = 0


def check(label, condition):
    global passed

    if not condition:
        raise AssertionError(f"FAIL: {label}")

    passed += 1
    print(f"PASS: {label}")


check(
    "Default request limit",
    get_body_limit("/api/auth/login") == DEFAULT_LIMIT,
)

check(
    "JD upload limit",
    get_body_limit("/jd/extract") == JD_UPLOAD_LIMIT,
)

check(
    "Audio upload limit",
    get_body_limit(
        "/api/interviews/test/transcribe"
    ) == AUDIO_UPLOAD_LIMIT,
)

response = client.post(
    "/test",
    content=b"hello",
)

check(
    "Normal request accepted",
    response.status_code == 200,
)

check(
    "Original request body preserved",
    response.json()["size"] == 5,
)

check(
    "Exact size limit accepted",
    client.post(
        "/test",
        content=b"x" * DEFAULT_LIMIT,
    ).status_code == 200,
)

check(
    "Oversized normal request rejected",
    client.post(
        "/test",
        content=b"x" * (DEFAULT_LIMIT + 1),
    ).status_code == 413,
)

check(
    "Oversized JD request rejected",
    client.post(
        "/jd/extract",
        content=b"x" * (JD_UPLOAD_LIMIT + 1),
    ).status_code == 413,
)

check(
    "Oversized audio request rejected",
    client.post(
        "/api/interviews/test/transcribe",
        content=b"x" * (AUDIO_UPLOAD_LIMIT + 1),
    ).status_code == 413,
)


def oversized_stream():
    yield b"x" * DEFAULT_LIMIT
    yield b"x"


check(
    "Oversized streamed request rejected",
    client.post(
        "/test",
        content=oversized_stream(),
    ).status_code == 413,
)

client.close()

print("\n" + "=" * 45)
print(f"PASSED: {passed}")
print("ALL REQUEST SIZE TESTS PASSED")
print("=" * 45)
