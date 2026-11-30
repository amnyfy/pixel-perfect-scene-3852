import json
import time
import urllib.request

URL = "http://127.0.0.1:11434/api/generate"

cases = [
    (
        "Python",
        "Generate one intermediate Python backend "
        "developer interview question about exception "
        "handling. Return only the question."
    ),
    (
        "PostgreSQL",
        "Generate one intermediate PostgreSQL interview "
        "question about transaction isolation. "
        "Return only the question."
    ),
    (
        "React",
        "Generate one intermediate React interview "
        "question about useEffect dependencies. "
        "Return only the question."
    ),
]

durations = []

for topic, prompt in cases:
    print("\n===== " + topic + " =====")

    payload = {
        "model": "qwen2.5:1.5b",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 8192,
            "num_predict": 128,
        },
    }

    request = urllib.request.Request(
        URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )

    started = time.perf_counter()

    try:
        with urllib.request.urlopen(
            request, timeout=120
        ) as response:
            result = json.load(response)

        elapsed = time.perf_counter() - started
        durations.append(elapsed)

        print("Question:", result.get("response", "").strip())
        print("Response time:", round(elapsed, 2), "seconds")

        count = result.get("eval_count", 0)
        duration = result.get("eval_duration", 0)

        if duration:
            print(
                "Generation speed:",
                round(count / (duration / 1e9), 2),
                "tokens/second"
            )

    except Exception as exc:
        print("ERROR:", exc)

print("\n===== BENCHMARK SUMMARY =====")
print("Successful requests:", len(durations), "/", len(cases))

if durations:
    print(
        "Average response time:",
        round(sum(durations) / len(durations), 2),
        "seconds"
    )
